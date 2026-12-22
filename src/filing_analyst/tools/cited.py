"""What the XBRL store holds for a fact an answer cites (D-052).

The agent cites a fact as text it wrote: "Revenues, fiscal year 2025, accession 0000...".
This looks the concept and accession up, so the page can show the reported value, its
period and its filing next to the citation. It reads the store only; the answer, and what
the verifier decided during the run, don't change.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from filing_analyst.tools import facts

ACCESSION = re.compile(r"\b\d{10}-\d{2}-\d{6}\b")
CONCEPT = re.compile(r"\b[A-Z][A-Za-z]{5,}\b")
YEAR = re.compile(r"\b(?:FY|fiscal(?:[ _]year)?)\s*(20\d\d)\b", re.IGNORECASE)
MAX_PERIODS = 6


@dataclass(frozen=True)
class StoredFact:
    concept: str
    value: float
    unit: str
    fiscal_year: int
    period_end: str
    accession: str


def stored(accession: str | None, description: str) -> list[StoredFact]:
    """The store's rows for the concepts, filing and fiscal years a citation names, or none
    if it names no concept the filing reports. A citation without a year gets every period
    the filing reports, newest first."""
    named = ACCESSION.findall(description) or ([accession] if accession else [])
    concepts = sorted(set(CONCEPT.findall(description)))
    if not named or not concepts:
        return []
    years = sorted({int(y) for y in YEAR.findall(description)})
    rows = facts.lookup(
        "SELECT concept, value, unit, fiscal_year, period_end, accession, days FROM facts "
        "WHERE list_contains(?, accession) AND list_contains(?, concept) "
        "AND (len(?) = 0 OR list_contains(?, fiscal_year)) "
        "ORDER BY concept, period_end DESC, days DESC",
        [named, concepts, years, years],
    )
    # A 10-K also tags quarters: keep the longest period that ends on each date.
    kept: dict[tuple[str, str, str], StoredFact] = {}
    for concept, value, unit, year, end, accn, _ in rows:
        key = (concept, unit, str(end))
        kept.setdefault(key, StoredFact(concept, value, unit, year, str(end), accn))
    return list(kept.values())[:MAX_PERIODS]
