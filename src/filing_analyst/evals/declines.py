"""Decline precision (D-043): how often a decline is right, from saved answer rows.

    python -m filing_analyst.evals.declines

For every saved run on the analyst set, counts the answers that decline on unanswerable
and on answerable questions, by two signals: the status the API would show ("declined"
from the agent's `answerable` flag, `api.status_of`) and the judge's label. Decline
precision is the declines on unanswerable questions over all declines; decline recall is
those declines over the unanswerable questions. No model call is made. Writes
evals/results/declines/analyst.json.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from filing_analyst.api import status_of

ANSWERS = Path("evals/results/answers")
OUT = Path("evals/results/declines/analyst.json")
UNANSWERABLE = "analyst-unanswerable"
JUDGED = ("correct", "incorrect", "declined")


def status_declines(row: dict[str, Any]) -> bool:
    return status_of(row["answer"], row["answerable_flag"] is not False) == "declined"


def judged_declines(row: dict[str, Any]) -> bool:
    if row["question_type"] == UNANSWERABLE:
        return row["label"] in ("correct", "declined")
    return bool(row["label"] == "declined")


def tally(declined: list[bool], unanswerable: list[bool]) -> dict[str, Any]:
    on_u = sum(d and u for d, u in zip(declined, unanswerable, strict=True))
    on_a = sum(d and not u for d, u in zip(declined, unanswerable, strict=True))
    n_u = sum(unanswerable)
    return {
        "on_unanswerable": on_u,
        "on_answerable": on_a,
        "precision": round(on_u / (on_u + on_a), 4) if on_u + on_a else None,
        "recall": round(on_u / n_u, 4) if n_u else None,
    }


def measure(rows: list[dict[str, Any]]) -> dict[str, Any]:
    unanswerable = [r["question_type"] == UNANSWERABLE for r in rows]
    judged = [r for r in rows if r["label"] in JUDGED]
    return {
        "questions": len(rows),
        "unanswerable": sum(unanswerable),
        "answerable": len(rows) - sum(unanswerable),
        "status": {
            **tally([status_declines(r) for r in rows], unanswerable),
            "no_answer": sum(status_of(r["answer"], True) == "no_answer" for r in rows),
        },
        "judged": {
            **tally(
                [judged_declines(r) for r in judged],
                [r["question_type"] == UNANSWERABLE for r in judged],
            ),
            "not_judged": len(rows) - len(judged),
        },
    }


def runs(root: Path = ANSWERS) -> dict[str, dict[str, Any]]:
    out = {}
    for path in sorted(root.glob("analyst_*/*/answers.jsonl")):
        rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        out[f"{path.parent.parent.name}/{path.parent.name}"] = measure(rows)
    return out


def main() -> None:
    measured = runs()
    report = {
        "definitions": "D-043: status = the API's 'declined' (answerable flag false); judged ="
        " the judge's label (on unanswerable, correct or declined; else declined)",
        "runs": measured,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1) + "\n")
    for name, m in measured.items():
        if name.startswith("analyst_test/"):
            print(name, json.dumps({k: m[k] for k in ("unanswerable", "status", "judged")}))


if __name__ == "__main__":
    main()
