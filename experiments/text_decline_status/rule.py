"""A status read from the answer's first sentence: tried for the API and not kept (see
README.md, D-045).

Not imported by the package. This is the rule as it was scored on the analyst test split.

    uv run python experiments/text_decline_status/rule.py

writes the counts on the development rows (every agent run on analyst dev and stress) and
the final agent's test rows where the rule's status and the question disagree, with the
first sentence it read and how the next one opens.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ANSWERS = Path("evals/results/answers")
ROWS = ANSWERS / "analyst_test/final/answers.jsonl"
DEV = ["analyst_dev_agent*/*/answers.jsonl", "analyst_stress/*/answers.jsonl"]
OUT = Path("evals/results/declines/text_rule_d045_detail.json")
UNANSWERABLE = "analyst-unanswerable"

# The answer's first sentence declines (D-045): it says the figure is absent, states no
# figure, and doesn't turn to an answer.
_ABSENT = re.compile(
    r"\b(?:does|do|did) not (?:separately )?(?:report|disclose|present|carry)\b"
    r"|\bnot (?:separately |an? )?(?:reported|disclosed|applicable|meaningful)\b"
    r"|\b(?:cannot|can ?not|could not) be (?:calculated|computed|determined|derived)\b"
    r"|\(N/A\)",
    re.IGNORECASE,
)
_FIGURE = re.compile(r"\$\s?\d|\d\s?%|\d\s?(?:million|billion|thousand)\b|\bpercent\b", re.I)
_SENTENCE_END = re.compile(
    r"(?<!\bInc)(?<!\bCo)(?<!\bCorp)(?<!\bLtd)(?<!\bU\.S)(?<!\bNo)(?<!\bvs)[.!?](?=\s|$)"
)
_TURN = re.compile(r"^\W*(?:however|but|that said|instead)\b", re.IGNORECASE)


def declines_in_text(text: str) -> bool:
    """Whether the answer's first sentence declines (D-045)."""
    plain = re.sub(r"[*#_`]", "", text).strip()
    end = _SENTENCE_END.search(plain)
    first, rest = (plain[: end.end()], plain[end.end() :]) if end else (plain, "")
    return (
        bool(_ABSENT.search(first))
        and not _FIGURE.search(first)
        and " but " not in first.lower()
        and not _TURN.search(rest)
    )


def first_sentence(text: str) -> tuple[str, str]:
    plain = re.sub(r"[*#_`]", "", text).strip()
    end = _SENTENCE_END.search(plain)
    return (plain[: end.end()], plain[end.end() :]) if end else (plain, "")


def load(path: Path) -> list[dict[str, Any]]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def development() -> dict[str, Any]:
    every = [load(f) for p in DEV for f in sorted(ANSWERS.glob(p))]
    runs = [run for run in every if any("trace" in r for r in run)]  # agent runs only
    rows = [r for run in runs for r in run]
    unanswerable = [r for r in rows if r["question_type"] == UNANSWERABLE]
    answerable = [r for r in rows if r["question_type"] != UNANSWERABLE]
    fired = [r for r in answerable if declines_in_text(r["answer"])]
    return {
        "agent_runs": len(runs),
        "unanswerable": len(unanswerable),
        "flag_declines_unanswerable": sum(r["answerable_flag"] is False for r in unanswerable),
        "status_declines_unanswerable": sum(
            r["answerable_flag"] is False or declines_in_text(r["answer"]) for r in unanswerable
        ),
        "answerable": len(answerable),
        "rule_fires_on_answerable": len(fired),
        "labels_where_it_fires": sorted(r["label"] for r in fired),
    }


def main() -> None:
    misses = []
    for r in load(ROWS):
        declined = r["answerable_flag"] is False or declines_in_text(r["answer"])
        if declined != (r["question_type"] == UNANSWERABLE):
            first, rest = first_sentence(r["answer"])
            misses.append({"id": r["id"], "label": r["label"], "status_declined": declined,
                           "first_sentence": first, "next_opens": rest.strip()[:60]})  # fmt: skip
    report = {"development": development(), "test_run": str(ROWS.parent), "test_misses": misses}
    OUT.write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report["development"]), f"{len(misses)} test rows -> {OUT}")


if __name__ == "__main__":
    main()
