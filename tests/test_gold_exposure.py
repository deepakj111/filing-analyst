"""Gold exposure (D-044), from answer rows and a stand-in for the facts store. No model call."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from filing_analyst.datasets import analyst_set
from filing_analyst.evals import gold_exposure as ge

K10 = "0000000001-26-000010"
Q10 = "0000000001-26-000020"
RELEASE = "0000000001-26-000015"


def question(kind: str, inputs: list[dict[str, Any]], detail: str = "") -> dict[str, Any]:
    return {"type": kind, "inputs": inputs, "detail": detail}


def gold(accession: str, value: float, concept: str = "Revenues") -> dict[str, Any]:
    return {"accession": accession, "value": value, "concept": concept}


def answer(*sqls: str) -> dict[str, Any]:
    return {
        "trace": [
            {"step": 0, "companies": ["A"]},
            *({"step": 1, "tool": "xbrl_facts", "args": {"sql": s}, "worker": "A"} for s in sqls),
            {"step": 2, "tool": "calculator", "args": {"expression": "a / b"}},
        ]
    }


def store(results: dict[str, ge.Rows | None]) -> ge.RunSql:
    return lambda sql: results[sql]


def test_a_release_gold_is_the_later_10q_row_not_the_release() -> None:
    q = question(
        "release",
        [gold(RELEASE, 5e9)],
        f"Revenues for the quarter = 5,000,000,000 in the 10-Q {Q10}; printed in the release",
    )
    assert ge.gold_rows(q) == [(Q10, 5e9)]


def test_text_and_absence_questions_have_no_gold_row() -> None:
    assert ge.gold_rows(question("narrative", [gold(K10, 0.0, concept="")])) == []
    assert ge.gold_rows(question("unanswerable", [])) == []
    assert ge.gold_rows(question("false_premise", [gold(K10, 1.0)])) == []


def test_a_row_counts_only_with_its_accession_and_exact_value() -> None:
    rows: ge.Rows = [["Revenues", 5e9, K10], ["EarningsPerShareDiluted", 4.93, Q10]]
    assert ge.returned((K10, 5e9), rows)
    assert not ge.returned((Q10, 5e9), rows)  # the value, but in another filing
    assert ge.returned((Q10, 5e9), rows, any_accession=True)
    assert not ge.returned((Q10, 4.9), rows, any_accession=True)  # per-share: no rounding


def test_every_query_of_every_worker_is_rerun() -> None:
    q = question("ratio", [gold(K10, 5e9), gold(K10, 2e9, concept="OperatingIncomeLoss")])
    e = ge.exposure(
        answer("one", "two"),
        q,
        store({"one": [["Revenues", 5e9, K10]], "two": [["OperatingIncomeLoss", 2e9, K10]]}),
    )
    assert e == {"queries": 2, "metrics_table": False, "failed_or_cut": 0, "gold_rows": 2,
                 "gold_rows_returned": 2, "all_returned": True,
                 "all_values_returned": True}  # fmt: skip


def test_a_query_on_the_concept_map_is_noticed() -> None:
    sql = "SELECT f.value FROM facts f JOIN metrics m ON f.concept = m.concept"
    e = ge.exposure(answer(sql), question("single", [gold(K10, 5e9)]), store({sql: []}))
    assert e["metrics_table"]
    assert not ge.METRICS_TABLE.search("SELECT metric FROM facts WHERE concept = 'metrics'")


def test_a_failed_or_cut_query_returns_nothing_and_is_counted() -> None:
    q = question("single", [gold(K10, 5e9)])
    e = ge.exposure(answer("bad"), q, store({"bad": None}))
    assert (e["failed_or_cut"], e["all_returned"], e["all_values_returned"]) == (1, False, False)


def test_measure_counts_by_type_and_accuracy_groups_by_gold_source() -> None:
    questions = {
        "s": question("single", [gold(K10, 5e9)]),
        "n": question("narrative", [gold(K10, 0.0, concept="")]),
        "u": question("unanswerable", []),
    }
    rows = [{"id": "s", **answer("q")}, {"id": "n", **answer()}, {"id": "u", **answer("q")}]
    m = ge.measure(rows, questions, store({"q": [["Revenues", 5e9, K10]]}))
    assert (m["xbrl_row_questions"], m["all_gold_returned"], m["queries"]) == (1, 1, 2)
    assert m["by_type"]["narrative"]["queried_xbrl"] == 0
    unanswerable = m["by_type"]["unanswerable"]
    assert (unanswerable["queried_xbrl"], unanswerable["all_values_returned"]) == (1, 0)
    kinds = {i: q["type"] for i, q in questions.items()}
    scored = [{"id": "s", "correct": 1.0}, {"id": "n", "correct": 0.0}, {"id": "u", "correct": 1.0}]
    assert ge.accuracy(scored, kinds) == {
        "text": {"n": 1, "correct": 0.0},
        "xbrl_absence": {"n": 1, "correct": 1.0},
        "xbrl_row": {"n": 1, "correct": 1.0},
    }


def test_the_committed_accuracy_by_gold_source_follows_from_the_committed_rows() -> None:
    """The exposure counts need the facts store; the accuracy split needs only rows."""
    report = json.loads(Path("evals/results/gold_exposure/analyst_test.json").read_text())
    kinds = {q["id"]: q["type"] for q in analyst_set.questions()}
    for run, committed in report["accuracy"].items():
        assert ge.accuracy(ge.load(run), kinds) == committed
