"""A ratio for some companies and fiscal years, read from the XBRL store with no model (D-050).

`/compare` and `/screen` take tickers, a ratio and years: structured input, which a table
look-up can answer. The agent is for questions that arrive as text.

Each input is the value in the latest-filed 10-K that reports that fiscal year, from the
first concept in `facts.METRICS` the company reports for the year. A restated year
therefore shows its restated value. A cell is empty, with the reason, when an input isn't
reported, or when the denominator is zero or less.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from filing_analyst.datasets.analyst_questions import RATIOS
from filing_analyst.tools import facts


@dataclass(frozen=True)
class Reported:
    metric: str
    concept: str
    value: float  # USD
    period_end: str
    accession: str  # the 10-K it was read from


@dataclass(frozen=True)
class Cell:
    ticker: str
    fiscal_year: int
    value: float | None  # percent or USD, as the ratio's unit says
    inputs: tuple[Reported, ...]
    missing: str = ""  # why there is no value


def annual_values(tickers: list[str], metrics: list[str], years: list[int]) -> dict[
    tuple[str, str, int], Reported
]:  # fmt: skip
    """(ticker, metric, fiscal year) -> the value used, for every one that is reported."""
    wanted = [(m, c, i) for m in metrics for i, c in enumerate(facts.METRICS[m])]
    rows = facts.lookup(
        "SELECT ticker, concept, fiscal_year, value, period_end, accession FROM facts "
        "WHERE form = '10-K' AND unit = 'USD' AND days BETWEEN 330 AND 400 "
        "AND list_contains(?, ticker) AND list_contains(?, concept) "
        "AND list_contains(?, fiscal_year) ORDER BY filed DESC, accession DESC, period_end DESC",
        [tickers, [c for _, c, _ in wanted], years],
    )
    latest: dict[tuple[str, str, int], Reported] = {}
    for metric, concept, _ in sorted(wanted, key=lambda w: w[2]):  # first concept first
        for ticker, found, year, value, end, accession in rows:
            if found == concept:
                key = (ticker, metric, year)
                latest.setdefault(key, Reported(metric, concept, value, str(end), accession))
    return latest


def table(tickers: list[str], ratio: str, years: list[int]) -> list[Cell]:
    """One cell per company and year, in the order asked."""
    r = RATIOS[ratio]
    values = annual_values(tickers, list(r.parts), years)
    cells = []
    for ticker in tickers:
        for year in years:
            found = [values.get((ticker, part, year)) for part in r.parts]
            inputs = tuple(v for v in found if v is not None)
            absent = [p.replace("_", " ") for p, v in zip(r.parts, found, strict=True) if v is None]
            if absent:
                reason = f"no {' or '.join(absent)} tagged in a 10-K for fiscal {year}"
                cells.append(Cell(ticker, year, None, inputs, reason))
            elif r.unit == "percent" and inputs[1].value <= 0:
                reason = f"{r.parts[1].replace('_', ' ')} is zero or negative"
                cells.append(Cell(ticker, year, None, inputs, reason))
            else:
                cells.append(Cell(ticker, year, r.combine(inputs[0].value, inputs[1].value),
                                  inputs))  # fmt: skip
    return cells


def extreme(cells: list[Cell], highest: bool) -> str | None:
    """The ticker with the highest (or lowest) value; None unless every company has one."""
    scored = [(c.value, c.ticker) for c in cells if c.value is not None]
    if not scored or len(scored) != len(cells):
        return None
    return (max if highest else min)(scored)[1]


def fell(cells: list[Cell], from_year: int, to_year: int) -> list[str]:
    """Tickers whose value is lower in `to_year`; one missing either year is left out."""
    by = {(c.ticker, c.fiscal_year): c.value for c in cells}
    out = []
    for ticker in dict.fromkeys(c.ticker for c in cells):
        before, after = by.get((ticker, from_year)), by.get((ticker, to_year))
        if before is not None and after is not None and after < before:
            out.append(ticker)
    return out


MISALIGNED_DAYS = 92  # a quarter


def misaligned(cells: list[Cell]) -> int:
    """The widest gap, in days, between companies' year ends for one fiscal-year label, or 0
    if none passes a quarter. NVIDIA's fiscal 2024 ended eleven months before AMD's, so a
    ranking by label compares different periods."""
    widest = 0
    for year in {c.fiscal_year for c in cells}:
        ends = [date.fromisoformat(i.period_end) for c in cells if c.fiscal_year == year
                for i in c.inputs]  # fmt: skip
        if ends:
            widest = max(widest, (max(ends) - min(ends)).days)
    return widest if widest > MISALIGNED_DAYS else 0
