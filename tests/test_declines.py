"""Decline precision (D-043), from answer rows. No model call."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from filing_analyst.evals import declines

LONG = "The filing does not report this figure for that year."
ANSWER = "Walmart's capital expenditures for fiscal 2026 were $26,642 million."


def row(
    kind: str, label: str, answerable: bool | None = True, answer: str = LONG
) -> dict[str, Any]:
    return {"question_type": kind, "label": label, "answerable_flag": answerable, "answer": answer}


U, A = declines.UNANSWERABLE, "analyst-ratio"


def test_the_flag_can_miss_a_decline_that_the_status_reads_from_the_text() -> None:
    said_not_reported_but_flagged_answerable = row(U, "correct", answerable=True)
    assert declines.judged_declines(said_not_reported_but_flagged_answerable)
    assert not declines.flag_declines(said_not_reported_but_flagged_answerable)
    assert declines.status_declines(said_not_reported_but_flagged_answerable)


def test_a_decline_on_an_answerable_question_counts_against_precision() -> None:
    m = declines.measure([
        row(U, "correct", answerable=False),
        row(U, "declined", answerable=True),
        row(U, "correct", answerable=True, answer=ANSWER),
        row(A, "declined", answerable=False, answer=ANSWER),
        row(A, "correct", answer=ANSWER),
        row("analyst-false_premise", "correct", answer=ANSWER),
    ])  # fmt: skip
    assert (m["unanswerable"], m["answerable"]) == (3, 3)
    assert m["flag"] == {"on_unanswerable": 1, "on_answerable": 1, "precision": 0.5,
                         "recall": 0.3333, "no_answer": 0}  # fmt: skip
    assert m["status"] == {"on_unanswerable": 2, "on_answerable": 1, "precision": 0.6667,
                           "recall": 0.6667, "no_answer": 0}  # fmt: skip
    assert m["judged"] == {"on_unanswerable": 3, "on_answerable": 1, "precision": 0.75,
                           "recall": 1.0, "not_judged": 0}  # fmt: skip


def test_no_answer_and_unjudged_rows_are_counted_apart() -> None:
    m = declines.measure([
        row(U, "unjudged", answerable=False, answer=""),
        row(A, "error", answerable=True),
        row(A, "correct"),
    ])  # fmt: skip
    assert m["status"]["no_answer"] == 1 and m["status"]["on_unanswerable"] == 0
    assert m["flag"]["on_unanswerable"] == 0
    assert m["judged"]["not_judged"] == 2
    assert m["judged"]["precision"] is None and m["judged"]["recall"] is None


def test_it_reads_every_saved_analyst_run(tmp_path: Path) -> None:
    for name in ("analyst_test/final", "analyst_dev_agent/all", "fb_test/x"):
        path = tmp_path / name / "answers.jsonl"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(row(U, "correct", answerable=False)) + "\n")
    assert sorted(declines.runs(tmp_path)) == ["analyst_dev_agent/all", "analyst_test/final"]
