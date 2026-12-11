"""Exact 95% intervals for the share of answers judged correct in saved runs (D-049).

    python -m filing_analyst.evals.intervals analyst_test analyst_test/rag_w4000 ...

No model call. For each run: the questions judged, how many were correct, the share,
the percentile bootstrap interval its summary reports, and the Clopper-Pearson interval.
The bootstrap's upper end cannot pass the share observed, which near 1.0 makes it too
narrow; the exact interval does not have that problem.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from filing_analyst.evals.stats import exact_ci

RESULTS = Path("evals/results/answers")
OUT_DIR = Path("evals/results/intervals")


def run_interval(rows: list[dict[str, Any]], bootstrap: list[float] | None) -> dict[str, Any]:
    judged = [r for r in rows if r.get("label") not in ("error", "unjudged")]
    correct = round(sum(float(r["correct"]) for r in judged))
    lo, hi = exact_ci(correct, len(judged))
    return {
        "judged": len(judged),
        "correct": correct,
        "share": round(correct / len(judged), 4),
        "bootstrap_ci95": bootstrap,
        "exact_ci95": [round(lo, 4), round(hi, 4)],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else "")
    parser.add_argument("name", help="name of the report")
    parser.add_argument("runs", nargs="+", help="run directories under evals/results/answers")
    args = parser.parse_args()
    report = {}
    for run in args.runs:
        lines = (RESULTS / run / "answers.jsonl").read_text(encoding="utf-8").splitlines()
        summary = json.loads((RESULTS / run / "summary.json").read_text(encoding="utf-8"))
        bootstrap = summary["results"]["correct"]["ci95"]
        report[run] = run_interval([json.loads(x) for x in lines], bootstrap)
        print(run, json.dumps(report[run]))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{args.name}.json"
    out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
