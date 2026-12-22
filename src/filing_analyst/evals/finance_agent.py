"""Run the frozen final agent on the Finance Agent Benchmark's public questions (D-038).

    python -m filing_analyst.evals.finance_agent --load-facts    # once: the facts store
    python -m filing_analyst.evals.finance_agent                 # the run, 2 at a time
    python -m filing_analyst.evals.finance_agent --ids fab_01    # a trial; nothing committed

The agent is the final one of D-037 (orchestrator, verifier, critic; its settings are read
from the frozen test config), with tools that reach any company on EDGAR as of AS_OF.
Each answer is graded against its rubric (`evals.rubric`).

Full rows, with the question and the grader's reasons, go to data/finance_agent/runs/
(not tracked). The committed rows hold no question or rubric text: the dataset has no
license.
"""

from __future__ import annotations

import argparse
import json
import time
import tomllib
from collections import Counter
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from functools import lru_cache, partial
from pathlib import Path
from typing import Any

import duckdb
import numpy as np

from filing_analyst.agent.critic import criticise
from filing_analyst.agent.edgar_tools import edgar_toolset, system_prompt
from filing_analyst.agent.orchestrator import run_orchestrator
from filing_analyst.config import get_settings
from filing_analyst.datasets import finance_agent
from filing_analyst.datasets.finance_agent import Question
from filing_analyst.evals.answers import estimate_cost
from filing_analyst.evals.faithfulness import check_row, fact_values
from filing_analyst.evals.provenance import git_state
from filing_analyst.evals.rubric import RUBRIC_VERSION, all_must_pass, grade, score
from filing_analyst.evals.stats import bootstrap_ci
from filing_analyst.generate.answer import Answer
from filing_analyst.llm import LLM, ResponseCache
from filing_analyst.tools import edgar_wide, facts

AS_OF = date(2026, 3, 31)
FROZEN = Path("evals/configs/analyst_test.toml")  # the final agent's settings (D-037)
RUN = "final"
COMMITTED = Path("evals/results/finance_agent")


def facts_path() -> Path:
    return get_settings().data_dir / "finance_agent" / "facts.duckdb"


def runs_dir() -> Path:
    return get_settings().data_dir / "finance_agent" / "runs"


def frozen_run() -> dict[str, Any]:
    spec = tomllib.loads(FROZEN.read_text())
    run: dict[str, Any] = next(r for r in spec["run"] if r["name"] == RUN)
    if not (run.get("orchestrate") and run.get("critic") and run.get("verify")):
        raise SystemExit(f"the {RUN!r} run of {FROZEN} is not the final agent")
    return {**run, "judge_model": spec.get("judge_model")}


def load_facts(questions: Sequence[Question], path: Path, as_of: date = AS_OF) -> int:
    """Every named company's XBRL facts, without any filed after `as_of`."""
    tickers = list(dict.fromkeys(t for q in questions for t in finance_agent.tickers(q.question)))
    facts.load(tickers, path, resolve=edgar_wide.company)
    con = duckdb.connect(str(path))
    try:
        con.execute("DELETE FROM facts WHERE filed > ?", [as_of])
        row = con.execute("SELECT count(*) FROM facts").fetchone()
    finally:
        con.close()
    return int(row[0]) if row else 0


Page = Callable[[str, int], str]
Lookup = Callable[[str, str], list[float]]


def edgar_sources(store: Path) -> tuple[Page, Lookup]:
    """What the verifier reads (D-036) over these tools: the pages `search_filing`
    returned, and the facts in this run's store."""

    @lru_cache(maxsize=64)
    def pages(doc_name: str) -> tuple[str, ...]:
        try:
            return tuple(edgar_wide.pages_of(doc_name))
        except (LookupError, ValueError, StopIteration):
            # A cited name that names no filing confirms nothing. A network or disk
            # failure is not caught: it fails the question, which is then counted as an
            # error, rather than being cached as a filing with no pages.
            return ()

    def page(doc_name: str, number: int) -> str:
        found = pages(doc_name)
        return found[number] if 0 <= number < len(found) else ""

    def lookup(filing: str, description: str) -> list[float]:
        return fact_values(filing, description, store)

    return page, lookup


def as_row(answer: Answer) -> dict[str, Any]:
    return {"answer": answer.text, "cited_pages": answer.cited_pages,
            "cited_facts": answer.cited_facts}  # fmt: skip


def verifier(page: Page, lookup: Lookup) -> Callable[[Answer], list[str]]:
    """The figures of an answer that nothing it cites confirms, as written."""

    def check(answer: Answer) -> list[str]:
        return [f.text for f in check_row(as_row(answer), page, lookup)[1]]

    return check


def evaluate(
    q: Question,
    run: dict[str, Any],
    embed_llm: LLM,
    gen_llm: LLM,
    grader_llm: LLM,
    store: Path,
) -> dict[str, Any]:
    s = get_settings()
    model = run.get("model", s.generation_model)
    judge_model = run.get("judge_model") or s.judge_model
    page, lookup = edgar_sources(store)
    check = verifier(page, lookup)
    started = time.monotonic()
    agent = run_orchestrator(
        gen_llm,
        q.question,
        edgar_toolset(embed_llm, AS_OF, store),
        model=model,
        step_limit=int(run["step_limit"]),
        thinking_budget=run.get("thinking_budget"),
        check=check,
        system=system_prompt(AS_OF),
    )
    agent = criticise(
        gen_llm, q.question, agent, model=model,
        thinking_budget=run.get("thinking_budget"), check=check,
    )  # fmt: skip
    seconds = time.monotonic() - started
    answer = agent.answer
    verdict = grade(grader_llm, q.question, q.criteria, answer.text, model=judge_model)
    stated, missing = check_row(as_row(answer), page, lookup)
    return {
        **identity(q),
        "question": q.question,
        "answer": answer.text,
        "answerable": answer.answerable,
        "parse_failed": answer.parse_failed,
        "cited_pages": answer.cited_pages,
        "cited_facts": answer.cited_facts,
        "met": list(verdict.met),
        "reasons": list(verdict.reasons),
        "severity": [c.severity for c in q.criteria],
        "must_pass": [c.must_pass for c in q.criteria],
        "score": round(score(q.criteria, verdict.met), 2),
        "all_must_pass": all_must_pass(q.criteria, verdict.met),
        "figures": len(stated),
        "figures_confirmed": len(stated) - len(missing),
        "steps": agent.steps,
        "tool_calls": agent.tool_calls,
        "stopped": agent.stopped,
        "flagged": agent.flagged,
        # Wall time with every reply cached is not the time of a live run.
        "seconds": round(seconds, 1),
        "gen_input_tokens": answer.input_tokens,
        "gen_output_tokens": answer.output_tokens,
        "grader_input_tokens": verdict.input_tokens,
        "grader_output_tokens": verdict.output_tokens,
        "trace": agent.trace,
    }


def identity(q: Question) -> dict[str, Any]:
    return {"id": q.id, "number": q.number, "question_type": q.question_type,
            "needs_price": q.needs_price, "fingerprint": q.fingerprint}  # fmt: skip


def evaluate_safely(q: Question, **kwargs: Any) -> dict[str, Any]:
    try:
        return evaluate(q, **kwargs)
    except Exception as exc:  # written and counted; --fill-errors runs it again
        return {
            **identity(q),
            "question": q.question,
            "error": f"{type(exc).__name__}: {exc}"[:500],
        }


# Committed rows leave out the question, the grader's reasons (which quote the criteria)
# and the trace (which repeats the question). An answer that copies a run of the question
# has it replaced by a marker.
PRIVATE = ("question", "reasons", "trace")
COPIED = 40  # characters in a row shared with the question
MARKER = "[question text]"


def without_question(answer: str, question: str, n: int = COPIED) -> str:
    """The answer with every run of `n` or more characters copied from the question
    replaced by a marker."""
    spans: list[tuple[int, int]] = []
    for i in range(len(question) - n + 1):
        start = answer.find(question[i : i + n])
        while start != -1:
            spans.append((start, start + n))
            start = answer.find(question[i : i + n], start + 1)
    merged: list[list[int]] = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    for a, b in reversed(merged):
        answer = answer[:a] + MARKER + answer[b:]
    return answer


def public(row: dict[str, Any]) -> dict[str, Any]:
    kept = {k: v for k, v in row.items() if k not in PRIVATE}
    if "answer" in kept:
        kept["answer"] = without_question(kept["answer"], row.get("question", ""))
    return kept


def group(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    done = [r for r in rows if "error" not in r]
    scores = [r["score"] for r in done]
    passed = [1.0 if r["all_must_pass"] else 0.0 for r in done]
    out: dict[str, Any] = {"questions": len(rows), "graded": len(done)}
    if done:
        lo, hi = bootstrap_ci(scores)
        plo, phi = bootstrap_ci(passed)
        out["score"] = {
            "mean": round(float(np.mean(scores)), 1),
            "ci": [round(lo, 1), round(hi, 1)],
        }
        out["all_must_pass"] = {"share": round(float(np.mean(passed)), 3),
                                "ci": [round(plo, 3), round(phi, 3)]}  # fmt: skip
    return out


def summarize(rows: Sequence[dict[str, Any]], model: str, judge_model: str) -> dict[str, Any]:
    done = [r for r in rows if "error" not in r]
    types = sorted({r["question_type"] for r in rows})
    gen = estimate_cost(model, sum(r["gen_input_tokens"] for r in done),
                        sum(r["gen_output_tokens"] for r in done))  # fmt: skip
    graded = estimate_cost(judge_model, sum(r["grader_input_tokens"] for r in done),
                           sum(r["grader_output_tokens"] for r in done))  # fmt: skip
    figures = sum(r["figures"] for r in done)
    confirmed = sum(r["figures_confirmed"] for r in done)
    seconds = [r["seconds"] for r in done]
    return {
        "overall": group(rows),
        "no_price": group([r for r in rows if not r["needs_price"]]),
        "price": group([r for r in rows if r["needs_price"]]),
        "by_type": {t: group([r for r in rows if r["question_type"] == t]) for t in types},
        "errors": len(rows) - len(done),
        # Why the answering agent stopped: "answered", or a limit such as "step_limit" (the
        # frozen 6 steps). For a question split by company it is the combining agent's
        # reason; `steps` adds up the workers' steps and the combiner's.
        "stopped": dict(sorted(Counter(str(r.get("stopped")) for r in done).items())),
        "faithfulness": {
            "figures": figures,
            "confirmed": confirmed,
            "share": round(confirmed / figures, 4) if figures else None,
        },
        "estimated_cost_usd": {"generation": round(gen, 3), "grader": round(graded, 3)},
        "seconds": {
            "p50": round(float(np.percentile(seconds, 50)), 1),
            "p95": round(float(np.percentile(seconds, 95)), 1),
        }
        if seconds
        else None,
    }


def write(directory: Path, rows: Sequence[dict[str, Any]], summary: dict[str, Any]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "answers.jsonl").open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    (directory / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else "")
    parser.add_argument(
        "--load-facts", action="store_true", help="build the facts store, then stop"
    )
    parser.add_argument("--ids", default=None, help="a trial on these questions (comma-separated)")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--offline", action="store_true", help="cached replies only")
    parser.add_argument("--fill-errors", action="store_true",
                        help="re-run only the questions the saved run failed on")  # fmt: skip
    args = parser.parse_args()

    questions = finance_agent.load()
    store = facts_path()
    if args.load_facts:
        print(f"{load_facts(questions, store)} facts in {store}")
        return
    if not store.exists():
        raise SystemExit(f"{store} not found; run with --load-facts first")
    trial = bool(args.ids)
    if trial:
        wanted = set(args.ids.split(","))
        questions = [q for q in questions if q.id in wanted]

    s = get_settings()
    run = frozen_run()
    model = run.get("model", s.generation_model)
    judge_model = run.get("judge_model") or s.judge_model
    cache = ResponseCache(s.cache_path)
    embed_llm = LLM(cache=cache, namespace="embeddings", offline=args.offline)
    # One namespace for trials and the run: a trial's replies are the run's.
    gen_llm = LLM(cache=cache, namespace=f"answers:finance_agent:{RUN}:r0", offline=args.offline)
    grader_llm = LLM(cache=cache, namespace=f"rubric:{RUBRIC_VERSION}:{judge_model}",
                     offline=args.offline)  # fmt: skip

    git = git_state()
    started = time.time()
    full_dir = runs_dir() / (f"{RUN}_trial" if trial else RUN)
    kept: dict[str, dict[str, Any]] = {}
    todo = questions
    if args.fill_errors:
        saved = [json.loads(x) for x in (full_dir / "answers.jsonl").read_text().splitlines()]
        kept = {r["id"]: r for r in saved if "error" not in r}
        todo = [q for q in questions if q.id not in kept]
        print(f"filling {len(todo)} failed questions; {len(kept)} kept")
    task = partial(evaluate_safely, run=run, embed_llm=embed_llm, gen_llm=gen_llm,
                   grader_llm=grader_llm, store=store)  # fmt: skip
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        fresh = {r["id"]: r for r in pool.map(task, todo)}
    rows = [kept[q.id] if q.id in kept else fresh[q.id] for q in questions]

    summary = {
        "dataset": "finance_agent v2.1 public questions",
        "as_of": str(AS_OF),
        "run": run,
        "models": {"generator": model, "grader": judge_model},
        "versions": {"rubric": RUBRIC_VERSION},
        "questions": len(questions),
        "results": summarize(rows, model, judge_model),
        "git": git,
        "seconds": round(time.time() - started, 1),
        "api_retries": {"generation": dict(gen_llm.retries), "grader": dict(grader_llm.retries)},
        "offline": args.offline,
    }
    if args.fill_errors:
        first = json.loads((full_dir / "summary.json").read_text())
        summary["git"], summary["fill_git"] = first["git"], git
        summary["filled_errors"] = sorted(fresh)
    write(full_dir, rows, summary)
    if not trial:
        write(COMMITTED / RUN, [public(r) for r in rows], summary)
    r = summary["results"]
    print(json.dumps({"overall": r["overall"], "errors": r["errors"],
                      "cost": r["estimated_cost_usd"]}, indent=1))  # fmt: skip
    for row in rows:
        if "error" in row:
            print(f"{row['id']}: {row['error']}")
        else:
            print(f"{row['id']}: score {row['score']} must-pass {row['all_must_pass']} "
                  f"steps {row['steps']} stopped {row['stopped']}")  # fmt: skip


if __name__ == "__main__":
    main()
