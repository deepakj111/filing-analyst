"""A negative control for the faithfulness check (D-046): how many figures it confirms by
chance.

    python -m filing_analyst.evals.chance_control dev analyst_dev_agent/agent_verify ...

Each answer's figures are checked twice: against its own citations, as the metric does,
and against the citations of another answer in the same run, one that shares the fewest
companies with it (ties broken by a seeded draw). Another company's pages and facts hold
none of this answer's figures, so whatever they confirm is chance. The shares are split
into figures written to at least `CHECKABLE_DIGITS` significant digits and rounder ones.
No model call; needs the filings and facts store under data/.
Writes evals/results/faithfulness/control_<name>.json.
"""

from __future__ import annotations

import argparse
import json
import random
from collections.abc import Callable
from pathlib import Path
from typing import Any

from filing_analyst.datasets import analyst_set
from filing_analyst.evals.faithfulness import (
    CHECKABLE_DIGITS,
    RESULTS,
    fact_values,
    page_text,
    score_row_checkable,
)

OUT_DIR = Path("evals/results/faithfulness")
STRESS = Path("evals/datasets/analyst_stress.jsonl")
SEED = 0

Page = Callable[[str, int], str]
Lookup = Callable[[str, str], list[float]]


def tickers() -> dict[str, set[str]]:
    qs = analyst_set.questions()
    if STRESS.exists():
        qs += [json.loads(x) for x in STRESS.read_text(encoding="utf-8").splitlines() if x]
    return {q["id"]: set(q.get("tickers", [])) for q in qs}


def partner(
    row: dict[str, Any], rows: list[dict[str, Any]], names: dict[str, set[str]], rng: random.Random
) -> dict[str, Any] | None:
    """Another answer with citations that shares the fewest companies with `row`."""
    mine = names.get(row["id"], set())
    cited = [
        o for o in rows if o["id"] != row["id"] and (o.get("cited_pages") or o.get("cited_facts"))
    ]
    if not cited:
        return None
    fewest = min(len(names.get(o["id"], set()) & mine) for o in cited)
    return rng.choice([o for o in cited if len(names.get(o["id"], set()) & mine) == fewest])


def share(confirmed: int, stated: int) -> float | None:
    return round(confirmed / stated, 4) if stated else None


def summary(counts: list[int]) -> dict[str, Any]:
    """[checkable confirmed, checkable stated, round confirmed, round stated] as a report."""
    return {
        "checkable": counts[:2],
        "round": counts[2:],
        "checkable_share": share(counts[0], counts[1]),
        "round_share": share(counts[2], counts[3]),
    }


def control_run(
    rows: list[dict[str, Any]],
    names: dict[str, set[str]],
    page: Page = page_text,
    lookup: Lookup = fact_values,
) -> dict[str, Any]:
    rng = random.Random(SEED)  # noqa: S311 (a reproducible draw, not a secret)
    rows = [r for r in rows if r.get("label") != "error" and not r.get("parse_failed")]
    own = [0, 0, 0, 0]
    other = [0, 0, 0, 0]
    shared = 0
    for row in rows:
        o = partner(row, rows, names, rng)
        if o is None:
            continue
        shared += bool(names.get(o["id"], set()) & names.get(row["id"], set()))
        swapped = {**row, "cited_pages": o.get("cited_pages", []),
                   "cited_facts": o.get("cited_facts", [])}  # fmt: skip
        for total, got in ((own, score_row_checkable(row, page, lookup)),
                           (other, score_row_checkable(swapped, page, lookup))):  # fmt: skip
            for i, v in enumerate(got):
                total[i] += v
    return {
        "answers": len(rows),
        "partners_sharing_a_company": shared,
        "own": summary(own),
        "other": summary(other),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else "")
    parser.add_argument("name", help="name of the report")
    parser.add_argument("runs", nargs="+", help="run directories under evals/results/answers")
    args = parser.parse_args()
    names = tickers()
    report: dict[str, Any] = {
        "definitions": f"D-046: own = figures confirmed by the answer's own citations; other = by "
        f"the citations of another answer in the run sharing the fewest companies (seed {SEED}). "
        f"checkable = written to at least {CHECKABLE_DIGITS} significant digits; [confirmed, "
        "stated].",
        "runs": {},
    }
    total = [0, 0, 0, 0]
    for run in args.runs:
        lines = (RESULTS / run / "answers.jsonl").read_text(encoding="utf-8").splitlines()
        r = control_run([json.loads(x) for x in lines if x.strip()], names)
        report["runs"][run] = r
        o = r["other"]
        for i, v in enumerate(o["checkable"] + o["round"]):
            total[i] += v
        print(f"{run}: own {r['own']['checkable_share']} (round {r['own']['round_share']}); "
              f"other {o['checkable_share']} (round {o['round_share']})")  # fmt: skip
    report["other_total"] = summary(total)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"control_{args.name}.json"
    out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(report["other_total"]), f"-> {out}")


if __name__ == "__main__":
    main()
