"""Numeric scoring of answers against exact gold values (EDGAR set)."""

import pytest

from filing_analyst.evals.numeric import candidates, score, within

MONEY = {"relative": 0.01}
PCT = {"absolute": 0.1}
EPS = {"absolute": 0.01}


@pytest.mark.parametrize(
    "answer",
    [
        "$215,938 million",
        "NVIDIA's total revenues for fiscal year 2026 were $215,938 million.",
        "Revenue was $215.9 billion in fiscal 2026.",
        "About 216 billion dollars",
        "$215,938M",
    ],
)
def test_money_in_any_common_form(answer: str) -> None:
    assert score(answer, False, 215_938, "USD millions", MONEY) == "correct"


def test_years_and_bare_numbers_are_not_amounts() -> None:
    assert candidates("In fiscal year 2026 (page 51), revenue rose.", "USD millions") == []
    assert (
        score("In fiscal year 2026 (page 51)", False, 215_938, "USD millions", MONEY) == "unparsed"
    )


def test_first_amount_is_the_answer() -> None:
    # Leading with the prior year's figure is wrong even if the right one follows.
    answer = "Revenue was $130,497 million, compared with $215,938 million the year after."
    assert score(answer, False, 215_938, "USD millions", MONEY) == "incorrect"


def test_percent_needs_the_stated_precision() -> None:
    assert score("Revenue grew 65.5% year over year.", False, 65.5, "percent", PCT) == "correct"
    assert score("Growth was 65.6 percent.", False, 65.5, "percent", PCT) == "correct"
    assert score("About 65%.", False, 65.5, "percent", PCT) == "incorrect"
    assert score("Revenue changed by -3.2%.", False, -3.2, "percent", PCT) == "correct"


def test_per_share_amounts() -> None:
    assert (
        score("Diluted EPS was $4.90 in fiscal 2026.", False, 4.90, "USD/shares", EPS) == "correct"
    )
    assert score("Diluted earnings per share: 4.90", False, 4.90, "USD/shares", EPS) == "correct"
    assert score("$49.0 in fiscal year 2026", False, 4.90, "USD/shares", EPS) == "incorrect"


def test_negatives_and_declines() -> None:
    assert score("$1 million", True, 215_938, "USD millions", MONEY) == "declined"


def test_tolerances() -> None:
    assert within(213_800, 215_938, MONEY) and not within(213_700, 215_938, MONEY)
    assert within(4.2, 4.1, PCT) and not within(4.3, 4.1, PCT)


def test_parentheses_mean_negative_only_in_accounting_form() -> None:
    assert candidates("revenues rose $47,289 million (11.8%)", "percent") == [11.8]
    assert candidates("revenues rose $47,289 million (11.8%)", "USD millions") == [47_289.0]
    assert candidates("a change of (11.8)% in the year", "percent") == [-11.8]
    assert candidates("net loss of ($1,234) million", "USD millions") == [-1234.0]
    assert candidates("net loss of $(1,234) million", "USD millions") == [-1234.0]


def test_a_spaced_dash_is_not_a_minus_sign() -> None:
    assert candidates("operating margin - 4.2%", "percent") == [4.2]
    assert candidates("fell \N{MINUS SIGN}3.2% and -0.5%", "percent") == [-3.2, -0.5]


def test_a_bare_dollar_amount_in_full_is_whole_dollars() -> None:
    # analyst_single_016: the agent states the figure in dollars, not millions.
    answer = "AMD's gross profit was **$17,152,000,000** (or about **$17.152 billion**)."
    assert score(answer, False, 17_152, "USD millions", MONEY) == "correct"
    assert candidates("$6,045,347,000", "USD millions") == [6_045.347]
    # Six digits or fewer are still read as millions, as filing tables print them.
    assert candidates("total revenues of $713,163", "USD millions") == [713_163.0]


def test_negative_written_as_a_word() -> None:
    answer = "Free cash flow was negative $15,656 million (or -$15.656 billion)."
    assert score(answer, False, -15_656, "USD millions", MONEY) == "correct"


@pytest.mark.parametrize(
    "answer",
    [
        "Repurchases **decreased by 72.0%** (or changed by **-72.0%**).",
        "Repurchases decreased by **72.0%** from fiscal 2023.",
        "Repurchases fell 72.0% in the year.",
        "Repurchases decreased by $5,362 million (or approximately 72.0%), falling.",
        "Revenue decreased by $3,195 million, or approximately 72.0% (reported as a 72% decrease).",
    ],
)
def test_a_stated_decrease_makes_a_percentage_negative(answer: str) -> None:
    assert score(answer, False, -72.0, "percent", PCT) == "correct"


def test_a_decrease_to_a_level_or_an_increase_stays_positive() -> None:
    assert candidates("Gross margin decreased to 4.5% from 5.1%.", "percent") == [4.5, 5.1]
    assert candidates("it increased by $4,541 million, or approximately 36.5%", "percent") == [36.5]
    # Only percentages take their sign from a stated decrease; money amounts are levels.
    assert candidates("revenue decreased by $3,195 million", "USD millions") == [3_195.0]


def test_no_gold_amount_reads_as_whole_dollars() -> None:
    """The seven-digit rule assumes no gold is $1 trillion or more, in millions."""
    from filing_analyst.evals.rescore_numeric import numeric_gold

    money = [g.value for g in numeric_gold().values() if g.unit == "USD millions"]
    assert money and max(abs(v) for v in money) < 1e6
