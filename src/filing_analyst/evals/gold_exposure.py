"""Gold exposure (D-044): how often the agent's own XBRL queries returned the rows its gold
was built from.

    python -m filing_analyst.evals.gold_exposure analyst_test/final analyst_test/rag_w4000

The analyst set's numeric gold is a row of SEC's company facts (D-032), and `xbrl_facts`
serves the same snapshot, with the same fiscal-year labels. So an agent can answer such
a question by finding the row the gold came from. This measures how often it did.

Each `xbrl_facts` query in a saved answer's trace (workers' too) is run again on the
facts store; the store is read-only and runs on one thread, so a query returns what it
returned during the run. A gold input counts as *returned* when a row holds both its
accession and its value, and as *value returned* when a row holds its value under any
accession (a later 10-K repeats a year as a comparative, and many queries select no
accession column). For an earnings-release question
the gold's accession is the later 10-Q's, not the release's (D-032). No model call is made.

It also reports each run's accuracy by where the gold comes from: an XBRL row (single,
trend, ratio, peer, screen, release), the absence or direction of XBRL values
(unanswerable, false premise), or filing text (narrative). Needs `data/facts.duckdb`.
Writes evals/results/gold_exposure/<split>.json.
"""

from __future__ import annotations

import argparse
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from filing_analyst.agent.toolset import serialize
from filing_analyst.datasets import analyst_set
from filing_analyst.tools import facts

ANSWERS = Path("evals/results/answers")
OUT_DIR = Path("evals/results/gold_exposure")
TEN_Q = re.compile(r"in the 10-Q (\d{10}-\d{2}-\d{6})")
METRICS_TABLE = re.compile(r"\b(?:from|join)\s+metrics\b", re.IGNORECASE)

# Where each question type's gold comes from (D-032).
SOURCE = {
    "single": "xbrl_row", "trend": "xbrl_row", "ratio": "xbrl_row", "peer": "xbrl_row",
    "screen": "xbrl_row", "release": "xbrl_row",
    "unanswerable": "xbrl_absence", "false_premise": "xbrl_absence",
    "narrative": "text",
}  # fmt: skip

Rows = list[list[Any]]
RunSql = Callable[[str], Rows | None]


def gold_rows(q: dict[str, Any]) -> list[tuple[str, float]]:
    """(accession, value) of each XBRL row the gold was built from; empty for text gold."""
    if SOURCE.get(q["type"]) != "xbrl_row":
        return []
    out = []
    for i in q.get("inputs", []):
        if not i.get("concept"):
            return []
        accession = i["accession"]
        if q["type"] == "release":  # the release has no XBRL; the gold is the 10-Q's row
            m = TEN_Q.search(q.get("detail", ""))
            if m is None:
                return []
            accession = m.group(1)
        out.append((accession, float(i["value"])))
    return out


def run_sql(query: str) -> Rows | None:
    """The rows the model was sent for this query, or None if it failed or was cut: a cut
    result reached the model as text, not rows, so it is counted apart."""
    try:
        result = facts.sql(query)
    except (ValueError, TimeoutError):
        return None
    sent = serialize(result)
    return None if sent.get("truncated") else list(sent["rows"])


def same_value(v: Any, value: float) -> bool:
    """XBRL values are exact, so only float noise is allowed."""
    number = isinstance(v, (int, float)) and not isinstance(v, bool)
    return number and abs(v - value) <= 1e-9 * max(1.0, abs(value))


def returned(gold: tuple[str, float], rows: Rows, any_accession: bool = False) -> bool:
    accession, value = gold
    return any(
        (any_accession or accession in row) and any(same_value(v, value) for v in row)
        for row in rows
    )


def queries(row: dict[str, Any]) -> list[str]:
    return [
        str(t["args"].get("sql", ""))
        for t in row.get("trace", [])
        if t.get("tool") == "xbrl_facts" and isinstance(t.get("args"), dict)
    ]


def exposure(row: dict[str, Any], q: dict[str, Any], sql: RunSql = run_sql) -> dict[str, Any]:
    gold = gold_rows(q)
    sent: Rows = []
    failed = 0
    for text in queries(row):
        rows = sql(text)
        if rows is None:
            failed += 1
        else:
            sent += rows
    seen = [returned(g, sent) for g in gold]
    values = [returned(g, sent, any_accession=True) for g in gold]
    return {
        "queries": len(queries(row)),
        "metrics_table": any(METRICS_TABLE.search(q) for q in queries(row)),
        "failed_or_cut": failed,
        "gold_rows": len(gold),
        "gold_rows_returned": sum(seen),
        "all_returned": bool(gold) and all(seen),
        "all_values_returned": bool(gold) and all(values),
    }


def accuracy(rows: list[dict[str, Any]], kinds: dict[str, str]) -> dict[str, Any]:
    by: dict[str, list[float]] = {}
    for r in rows:
        by.setdefault(SOURCE[kinds[r["id"]]], []).append(float(r["correct"]))
    return {k: {"n": len(v), "correct": round(sum(v) / len(v), 4)} for k, v in sorted(by.items())}


def load(run: str) -> list[dict[str, Any]]:
    path = ANSWERS / run / "answers.jsonl"
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def measure(
    agent_rows: list[dict[str, Any]],
    questions: dict[str, dict[str, Any]],
    sql: RunSql = run_sql,
) -> dict[str, Any]:
    per_question = {r["id"]: exposure(r, questions[r["id"]], sql) for r in agent_rows}
    by_type: dict[str, dict[str, int]] = {}
    for qid, e in per_question.items():
        kind = questions[qid]["type"]
        t = by_type.setdefault(kind, {"questions": 0, "queried_xbrl": 0, "all_gold_returned": 0,
                                      "all_values_returned": 0})  # fmt: skip
        t["questions"] += 1
        t["queried_xbrl"] += e["queries"] > 0
        t["all_gold_returned"] += e["all_returned"]
        t["all_values_returned"] += e["all_values_returned"]
    with_gold = [e for e in per_question.values() if e["gold_rows"]]
    return {
        "by_type": dict(sorted(by_type.items())),
        "xbrl_row_questions": len(with_gold),
        "all_gold_returned": sum(e["all_returned"] for e in with_gold),
        "all_values_returned": sum(e["all_values_returned"] for e in with_gold),
        "queries": sum(e["queries"] for e in per_question.values()),
        "queries_failed_or_cut": sum(e["failed_or_cut"] for e in per_question.values()),
        "answers_querying_metrics_table": sum(e["metrics_table"] for e in per_question.values()),
        "per_question": per_question,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else "")
    parser.add_argument("agent", help="the agent run, e.g. analyst_test/final")
    parser.add_argument("others", nargs="*", help="runs to report accuracy for alongside it")
    args = parser.parse_args()
    questions = {q["id"]: q for q in analyst_set.questions()}
    kinds = {i: q["type"] for i, q in questions.items()}
    agent_rows = load(args.agent)
    report = {
        "definitions": "D-044: a gold input is returned when a row of one of the run's own "
        "xbrl_facts queries, re-run on the store, holds its accession and value (for a release, "
        "the 10-Q's accession); value returned: its value under any accession. Accuracy is "
        "grouped by where the gold comes from.",
        "agent": args.agent,
        "exposure": measure(agent_rows, questions),
        "accuracy": {run: accuracy(load(run), kinds) for run in [args.agent, *args.others]},
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{args.agent.split('/')[0]}.json"
    out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    e = report["exposure"]
    print(f"{e['all_gold_returned']} of {e['xbrl_row_questions']} XBRL-row questions: the "
          f"agent's queries returned every gold row ({e['all_values_returned']} every gold "
          "value, under any accession)")  # fmt: skip
    print(json.dumps(e["by_type"], indent=1))
    print(json.dumps(report["accuracy"], indent=1))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
