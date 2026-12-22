"""The no-model ratio table (D-050) and the look-up behind cited facts (D-052)."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pytest

from filing_analyst.tools import cited, facts, ratios

REVENUE, OCF = "Revenues", "NetCashProvidedByUsedInOperatingActivities"
CAPEX = "PaymentsToAcquirePropertyPlantAndEquipment"
OLD, NEW, QUARTER = "0000000001-24-000001", "0000000001-25-000001", "0000000001-25-000009"
ROWS = [
    # ticker, concept, value, period_end, days, fiscal_year, form, filed, accession
    ("AAA", REVENUE, 200.0, "2023-12-31", 364, 2023, "10-K", "2024-02-01", OLD),
    ("AAA", REVENUE, 210.0, "2023-12-31", 364, 2023, "10-K", "2025-02-01", NEW),  # restated
    ("AAA", REVENUE, 100.0, "2024-12-31", 365, 2024, "10-K", "2025-02-01", NEW),
    ("AAA", REVENUE, 30.0, "2024-12-31", 91, 2024, "10-K", "2025-02-01", NEW),  # a quarter
    ("AAA", REVENUE, 999.0, "2024-12-31", 365, 2024, "10-Q", "2025-05-01", QUARTER),
    ("AAA", CAPEX, 21.0, "2023-12-31", 364, 2023, "10-K", "2025-02-01", NEW),
    ("AAA", CAPEX, 20.0, "2024-12-31", 365, 2024, "10-K", "2025-02-01", NEW),
    ("AAA", OCF, -5.0, "2024-12-31", 365, 2024, "10-K", "2025-02-01", NEW),
    ("BBB", "RevenueFromContractWithCustomerExcludingAssessedTax", 50.0, "2024-01-28", 364, 2024,
     "10-K", "2024-03-01", "0000000002-24-000001"),
    ("BBB", CAPEX, 1.0, "2024-01-28", 364, 2024, "10-K", "2024-03-01", "0000000002-24-000001"),
]  # fmt: skip


@pytest.fixture(autouse=True)
def _store(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    path = tmp_path / "facts.duckdb"
    con = duckdb.connect(str(path))
    con.execute(
        "CREATE TABLE facts (ticker VARCHAR, concept VARCHAR, value DOUBLE, period_end DATE, "
        "days INTEGER, fiscal_year INTEGER, form VARCHAR, filed DATE, accession VARCHAR, "
        "unit VARCHAR DEFAULT 'USD')"
    )
    con.executemany(
        "INSERT INTO facts (ticker, concept, value, period_end, days, fiscal_year, form, filed, "
        "accession) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ROWS,
    )
    con.close()
    monkeypatch.setattr(facts, "store_path", lambda: path)


def test_a_cell_uses_the_annual_value_of_the_latest_10k() -> None:
    old, new = ratios.table(["AAA"], "capex_intensity", [2023, 2024])
    assert old.value == pytest.approx(10.0)  # 21 / 210, the restated revenue
    assert new.value == pytest.approx(20.0)  # not the quarter, not the 10-Q
    assert {i.accession for i in new.inputs} == {NEW}


def test_companies_are_ranked_and_compared_across_years() -> None:
    cells = ratios.table(["AAA", "BBB"], "capex_intensity", [2024])
    assert (ratios.extreme(cells, True), ratios.extreme(cells, False)) == ("AAA", "BBB")
    assert ratios.misaligned(cells) == 338  # both "fiscal 2024", eleven months apart
    both = ratios.table(["AAA", "BBB"], "capex_intensity", [2023, 2024])
    assert ratios.fell(both, 2023, 2024) == []  # AAA rose; BBB has no 2023
    assert ratios.extreme(both, True) is None  # never ranks a list with a gap in it


def test_a_missing_or_meaningless_input_gives_a_reason_not_a_number() -> None:
    [absent] = ratios.table(["BBB"], "gross_margin", [2024])
    assert absent.value is None and "no gross profit" in absent.missing
    [negative] = ratios.table(["AAA"], "capex_to_ocf", [2024])
    assert negative.value is None and "zero or negative" in negative.missing


def test_a_cited_fact_is_resolved_to_the_year_it_names() -> None:
    [one] = cited.stored(None, f"Revenues, fiscal year 2024, accession {NEW}")
    assert (one.value, one.period_end) == (100.0, "2024-12-31")
    every = cited.stored(NEW, "Revenues")  # no year named: every period the filing reports
    assert [f.fiscal_year for f in every] == [2024, 2023]


def test_text_that_names_no_tagged_fact_resolves_to_nothing() -> None:
    assert cited.stored(NEW, "Gross margin percentage: 62.7%") == []
    assert cited.stored(None, "Revenues, fiscal year 2024") == []


def test_a_query_that_needs_too_much_memory_is_an_error_not_a_crash() -> None:
    with pytest.raises(ValueError, match="query failed"):
        facts.sql("SELECT list(a.range + b.range) FROM range(20000) a, range(20000) b")
