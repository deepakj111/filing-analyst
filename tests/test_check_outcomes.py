"""Verifier and critic outcomes read from saved traces (D-048)."""

import pytest

from filing_analyst.evals import check_outcomes
from filing_analyst.evals.check_outcomes import (
    calculator_values,
    computed_percentage,
    percentages,
    run_outcomes,
)
from filing_analyst.evals.faithfulness import Figure


def test_calculator_calls_are_re_run_with_their_steps() -> None:
    trace = [
        {
            "tool": "calculator",
            "args": {"expression": "(a - b) / b * 100", "inputs": {"a": 120.5, "b": 100}},
        },
        {"tool": "calculator", "args": {"expression": "a / 0", "inputs": {"a": 1}}},
        {"tool": "xbrl_facts", "args": {"sql": "SELECT 1"}},
    ]
    assert calculator_values(trace) == [20.5, 0.205, 20.5, 20.5]


def test_steps_with_thousands_separators_and_exponents_are_read() -> None:
    trace = [
        {
            "tool": "calculator",
            "args": {"expression": "(a - b) / c", "inputs": {"a": 5000, "b": 1200, "c": 2}},
        },
        {"tool": "calculator", "args": {"expression": "a * b", "inputs": {"a": -2500, "b": 1000}}},
    ]
    # "5,000 - 1,200 = 3,800", "3,800 / 2 = 1,900", "-2,500 * 1,000 = -2.5e+06"
    assert calculator_values(trace) == [3800.0, 1900.0, 1900.0, -2_500_000.0, -2_500_000.0]


def test_percentages_keep_their_written_precision() -> None:
    assert percentages("margin of 6.2% (or 6.20\\%), up 7%") == [
        (6.2, 0.05),
        (6.2, 0.005),
        (7.0, 0.5),
    ]
    assert computed_percentage(6.2, 0.05, [0.0623]) and computed_percentage(6.2, 0.05, [6.18])
    assert not computed_percentage(6.2, 0.05, [6.3, 0.064])


def test_outcomes_of_the_verifier_and_the_critic(monkeypatch: pytest.MonkeyPatch) -> None:
    figure = Figure(20_500_000.0, 500_000.0, True, "$20.5 million", 3)
    stray = Figure(7_000_000.0, 500_000.0, True, "$7 million", 1)
    monkeypatch.setattr(check_outcomes, "check_row", lambda r: ([figure, stray], [figure, stray]))
    calc = {"tool": "calculator", "args": {"expression": "a - b", "inputs": {"a": 30.5, "b": 10}}}
    rows = [
        {
            "id": "kept",
            "label": "correct",
            "answer": "up 20.5%",
            "trace": [
                calc,
                {"verify": ["$7"], "revised": False},
                {"critic": "revise", "revised": True, "check": ["$7"], "revised_again": False},
            ],
        },
        {
            "id": "fixed",
            "label": "correct",
            "answer": "",
            "trace": [{"verify": ["$7"], "revised": True}, {"critic": "ok", "revised": False}],
        },
        {"id": "failed", "label": "error", "answer": "", "trace": []},
    ]
    out = run_outcomes(rows)
    assert out["answers"] == 2
    assert out["verifier"] == {"flagged": 2, "replaced": 1, "kept_first": ["kept"]}
    assert out["critic"] == {
        "revised": 1,
        "revision_flagged": 1,
        "revised_again": 0,
        "shipped_flagged": ["kept"],
    }
    shipped = out["shipped"]
    assert (shipped["unconfirmed_figures"], shipped["computed"], shipped["not_computed"]) == (
        4,
        1,
        3,
    )
    assert shipped["not_computed_by_answer"] == {
        "kept": ["$7 million"],
        "fixed": ["$20.5 million", "$7 million"],
    }
    assert out["percentages"] == {"stated": 1, "equal_a_calculation": 1}
