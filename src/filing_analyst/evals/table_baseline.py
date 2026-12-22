"""The no-model baseline for peer comparisons and screens (D-050).

    python -m filing_analyst.evals.table_baseline

Answers every analyst test question of type peer or screen with `tools.ratios`, the look-up
behind POST /ratios, from the fields /compare and /screen take. Scored by exact match on
company names, and set beside the judged answers of the runs on the same questions. No model
call. The gold is computed from the same XBRL facts, so agreement is expected; what this
measures is what the agent adds when the input is already structured.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from filing_analyst.datasets import analyst_set
from filing_analyst.datasets.analyst_filings import companies
from filing_analyst.datasets.analyst_questions import RATIOS
from filing_analyst.tools import ratios

RESULTS = Path("evals/results/answers/analyst_test")
RUNS = ("rag_w4000", "agent_verify", "final")
OUT = Path("evals/results/table_baseline/analyst_test.json")


def answer(q: dict[str, Any], names: dict[str, str]) -> list[str]:
    """The company or companies the look-up gives, sorted by name."""
    ratio = next(k for k, r in RATIOS.items() if r.label in q["question"])
    cells = ratios.table(q["tickers"], ratio, q["fiscal_years"])
    if q["type"] == "peer":
        found = ratios.extreme(cells, " had the highest " in q["question"])
        return [names[found]] if found else []
    return sorted(names[t] for t in ratios.fell(cells, *q["fiscal_years"]))


def gold(q: dict[str, Any]) -> list[str]:
    return sorted(q["value"]) if isinstance(q["value"], list) else [q["value"]]


def main() -> None:
    names = {c.ticker: c.name for c in companies()}
    questions = [q for q in analyst_set.for_split("test") if q["type"] in ("peer", "screen")]
    judged = {
        run: {r["id"]: bool(r["correct"]) for r in map(json.loads, (
            RESULTS / run / "answers.jsonl").read_text(encoding="utf-8").splitlines())}
        for run in RUNS
    }  # fmt: skip
    ratios.table(["AAPL"], "gross_margin", [2024])  # opens the store, outside the timing
    rows, seconds = [], []
    for q in questions:
        start = time.perf_counter()
        given = answer(q, names)
        seconds.append(time.perf_counter() - start)
        rows.append({
            "id": q["id"], "type": q["type"], "answer": given, "gold": gold(q),
            "table": given == gold(q), **{run: judged[run][q["id"]] for run in RUNS},
        })  # fmt: skip
    report: dict[str, Any] = {
        "correct": {
            kind: {"questions": len(of), **{k: sum(r[k] for r in of) for k in ("table", *RUNS)}}
            for kind in ("peer", "screen")
            for of in [[r for r in rows if r["type"] == kind]]
        },
        "median_ms": round(sorted(seconds)[len(seconds) // 2] * 1000, 1),
        "rows": rows,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main()
