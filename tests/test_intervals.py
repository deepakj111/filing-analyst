"""Exact binomial intervals (D-049)."""

import pytest

from filing_analyst.evals.intervals import run_interval
from filing_analyst.evals.stats import exact_ci


def test_exact_interval_matches_closed_forms() -> None:
    # With every or no answer right, each end has a closed form: alpha/2 = p^n.
    assert exact_ci(10, 10) == pytest.approx((0.025 ** (1 / 10), 1.0))
    assert exact_ci(0, 10) == pytest.approx((0.0, 1 - 0.025 ** (1 / 10)))
    lo, hi = exact_ci(195, 196)
    assert hi == pytest.approx(0.975 ** (1 / 196))
    assert lo == pytest.approx(0.97190, abs=1e-5)
    assert exact_ci(5, 10) == pytest.approx((0.18709, 0.81291), abs=1e-5)


def test_exact_interval_refuses_impossible_counts() -> None:
    with pytest.raises(ValueError):
        exact_ci(3, 2)
    with pytest.raises(ValueError):
        exact_ci(0, 0)


def test_run_interval_counts_only_judged_rows() -> None:
    rows = [
        {"label": "correct", "correct": 1.0},
        {"label": "declined", "correct": 1.0},  # a right decline on an unanswerable question
        {"label": "incorrect", "correct": 0.0},
        {"label": "error", "correct": 0.0},
        {"label": "unjudged", "correct": 0.0},
    ]
    out = run_interval(rows, [0.3, 1.0])
    assert (out["judged"], out["correct"], out["share"]) == (3, 2, 0.6667)
    assert out["bootstrap_ci95"] == [0.3, 1.0]
    assert out["exact_ci95"] == [round(x, 4) for x in exact_ci(2, 3)]
