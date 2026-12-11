"""Faithfulness: the share of an answer's figures found in what the answer cites (D-036).

    python -m filing_analyst.evals.faithfulness stress analyst_stress/agent ...

A program decides, with no model. A *figure* is a money amount or large count the
answer states: a number with a "$", a scale word, or thousands separators. Percentages,
years, page numbers and small plain numbers are left out: the ratios these questions ask
for are computed by the agent and appear in no filing. Each distinct figure counts once
per answer.

A figure is *confirmed* when it equals, to the precision it is written with:
- a number printed on a cited page, read as units, thousands, millions or billions
  (a table's unit is rarely next to the number); or
- the value of a cited XBRL fact, looked up in the facts table by the cited filing's
  accession and concept. Every value the filing reports for the concept counts: the
  period the answer gives is not compared (D-048). The value the model writes inside a
  citation is never used.
  A figure written without a scale word may be the fact in thousands, millions or
  billions, as under an "in millions" heading.

A reply that was cut off carries no citations, so it is left out and counted.

Signs are ignored, since filings print outflows both ways. A difference or sum the agent
computed is not confirmed; that is the same for every setting compared.

A figure written to fewer than CHECKABLE_DIGITS significant digits ("$11 million", "$5.0
billion") is too round to check this way: checked against citations about other
companies, 40% of them matched by chance on dev and stress and 32% on test (D-046,
evals/results/faithfulness/control_dev.json and control_test.json). The metric reports
the share over the checkable figures beside the share over all of them, and counts the
round ones apart. The verifier inside the agent loop (`check_row`) still checks every
figure, as it was run.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from filing_analyst.datasets import analyst_corpus, financebench
from filing_analyst.ingest.pdf import load_or_parse
from filing_analyst.tools import facts

RESULTS = Path("evals/results/answers")
OUT_DIR = Path("evals/results/faithfulness")
logger = logging.getLogger(__name__)

_FIGURE = re.compile(
    r"(?<![\w.,-])(?P<dollar>\$)?\s?(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"(?![\d,]*\d)(?P<scale>\s?(?:billion|million|thousand|bn\b|mn\b|[BMK](?![A-Za-z])))?"
    r"(?P<pct>\s?\\?%|\s?percent)?",
    re.I,
)
_LATEX_GROUP = re.compile(r"\\(?:text|mathbf|mathrm|textbf)\{([^{}]*)\}")
_SCALES = {"billion": 1e9, "bn": 1e9, "b": 1e9, "million": 1e6, "mn": 1e6, "m": 1e6,
           "thousand": 1e3, "k": 1e3}  # fmt: skip
_PRINTED = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
_PAGE_UNITS = (1.0, 1e3, 1e6, 1e9)
_ACCESSION = re.compile(r"\b\d{10}-\d{2}-\d{6}\b")
_CONCEPT = re.compile(r"\b[A-Z][A-Za-z]{5,}\b")
CHECKABLE_DIGITS = 3


@dataclass(frozen=True)
class Figure:
    value: float  # in units
    half_step: float  # half of the last written digit, in units
    scaled: bool  # written with a scale word
    text: str = field(default="", compare=False)  # as written
    digits: int = field(default=0, compare=False)  # significant digits as written

    @property
    def checkable(self) -> bool:
        """Precise enough that a match is unlikely to be chance (D-046)."""
        return self.digits >= CHECKABLE_DIGITS


def figures(text: str) -> list[Figure]:
    # LaTeX writes "\$", "{,}" and "\text{ million}"; read them as plain text.
    text = text.replace("\\$", "$").replace("{,}", ",")
    text = _LATEX_GROUP.sub(r"\1", text)
    found: dict[Figure, None] = {}
    for m in _FIGURE.finditer(text):
        if m["pct"] or not (m["dollar"] or m["scale"] or "," in m["num"]):
            continue
        word = (m["scale"] or "").strip().lower()
        scale = _SCALES.get(word, 1.0)
        number = m["num"].replace(",", "")
        decimals = len(number.partition(".")[2])
        step = 0.5 * 10**-decimals * scale
        digits = len(number.replace(".", "").lstrip("0")) or 1
        found.setdefault(
            Figure(float(number) * scale, step, bool(word), m[0].strip(), digits), None
        )
    return list(found)


def confirmed(figure: Figure, printed: Iterable[float], values: Iterable[float]) -> bool:
    limit = figure.half_step * (1 + 1e-9)
    # Without a scale word, the answer may be in a unit its heading states ("in millions").
    units = (1.0,) if figure.scaled else _PAGE_UNITS
    if any(abs(figure.value - abs(v) / u) <= limit for v in values for u in units):
        return True
    return any(abs(figure.value - p * unit) <= limit for p in printed for unit in _PAGE_UNITS)


def printed_numbers(text: str) -> set[float]:
    return {float(n.replace(",", "")) for n in _PRINTED.findall(text)}


def fact_values(filing: str, description: str, path: Path | None = None) -> list[float]:
    """The values of the cited concepts in the cited filing, from the facts table (the
    analyst store, or the one at `path`). A failed query raises, as `facts.sql` does."""
    accessions = _ACCESSION.findall(f"{filing} {description}")
    if not accessions:
        accessions = [d.accession for d in analyst_corpus.documents() if d.doc_name == filing]
    concepts = sorted(set(_CONCEPT.findall(description)))
    if not accessions or not concepts:
        return []
    # Both lists hold only what the patterns above allow: digits and dashes, letters.
    quoted = (", ".join(f"'{x}'" for x in xs) for xs in (accessions, concepts))
    accession_list, concept_list = quoted
    result = facts.sql(
        "SELECT DISTINCT value FROM facts "  # noqa: S608
        f"WHERE accession IN ({accession_list}) AND concept IN ({concept_list})",
        path,
    )
    return [float(row[0]) for row in result["rows"]]


def verifier_fact_values(
    filing: str,
    description: str,
    path: Path | None = None,
    timed_out: list[str] | None = None,
) -> list[float]:
    """`fact_values` for the verifier, in the agent loop and in the API's response. A look-up
    that times out gives no values, as if the fact were not found: the figures it would have
    confirmed are left unconfirmed instead of failing the request (D-041). The fact is
    added to `timed_out` when one is given. The metric calls `fact_values`, which still
    raises, so a slow query cannot lower a score."""
    try:
        return fact_values(filing, description, path)
    except TimeoutError:
        logger.warning("fact look-up timed out; its figures are left unconfirmed")
        if timed_out is not None:
            timed_out.append(f"{filing} {description}")
        return []


@lru_cache(maxsize=64)
def _pages(doc_name: str) -> tuple[str, ...]:
    """A filing's page texts: an analyst-corpus filing, else a FinanceBench PDF. Before
    2026-12-06 only the analyst corpus was read, so every FinanceBench page citation
    confirmed nothing (D-036)."""
    for doc in analyst_corpus.documents():
        if doc.doc_name == doc_name:
            return tuple(p.text for p in doc.pages())
    path = financebench.pdf_path(doc_name)
    if path.exists():
        return tuple(p.text for p in load_or_parse(path, financebench.default_dir() / "parsed"))
    return ()  # a cited filing that isn't there confirms nothing


def page_text(doc_name: str, page: int) -> str:
    pages = _pages(doc_name)
    return pages[page] if 0 <= page < len(pages) else ""


def check_row(
    row: dict[str, Any],
    page: Callable[[str, int], str] = page_text,
    lookup: Callable[[str, str], list[float]] = fact_values,
) -> tuple[list[Figure], list[Figure]]:
    """The figures one answer states, and those among them that nothing cited confirms."""
    stated = figures(row.get("answer", ""))
    if not stated:
        return [], []
    printed: set[float] = set()
    for doc_name, number in {(d, p) for d, p in row.get("cited_pages", [])}:
        printed |= printed_numbers(page(doc_name, number))
    values = [v for filing, text in row.get("cited_facts", []) for v in lookup(filing, text)]
    return stated, [f for f in stated if not confirmed(f, printed, values)]


def score_row(
    row: dict[str, Any],
    page: Callable[[str, int], str] = page_text,
    lookup: Callable[[str, str], list[float]] = fact_values,
) -> tuple[int, int]:
    """(figures confirmed, figures stated) for one answer."""
    stated, missing = check_row(row, page, lookup)
    return len(stated) - len(missing), len(stated)


def score_row_checkable(
    row: dict[str, Any],
    page: Callable[[str, int], str] = page_text,
    lookup: Callable[[str, str], list[float]] = fact_values,
) -> tuple[int, int, int, int]:
    """(checkable figures confirmed, checkable figures stated, round figures confirmed,
    round figures stated) for one answer (D-046)."""
    stated, missing = check_row(row, page, lookup)
    out = [0, 0, 0, 0]
    for fig in stated:
        i = 0 if fig.checkable else 2
        out[i + 1] += 1
        out[i] += fig not in missing
    return out[0], out[1], out[2], out[3]


def score_run(rows: list[dict[str, Any]]) -> dict[str, Any]:
    answered = [r for r in rows if r.get("label") != "error"]
    split = {r["id"]: score_row_checkable(r) for r in answered if not r.get("parse_failed")}
    scores = {i: (c + rc, n + rn) for i, (c, n, rc, rn) in split.items()}
    done = sum(c for c, _ in scores.values())
    stated = sum(n for _, n in scores.values())
    checked = sum(s[0] for s in split.values())
    checkable = sum(s[1] for s in split.values())
    return {
        "answers": len(scores),
        "cut_off_left_out": len(answered) - len(scores),
        "answers_with_figures": sum(n > 0 for _, n in scores.values()),
        "figures": stated,
        "confirmed": done,
        "share": round(done / stated, 4) if stated else None,
        # D-046: the share over figures precise enough to check, and the round ones apart.
        "checkable_figures": checkable,
        "checkable_confirmed": checked,
        "checkable_share": round(checked / checkable, 4) if checkable else None,
        "round_figures": sum(s[3] for s in split.values()),
        "round_confirmed": sum(s[2] for s in split.values()),
        "per_question": {i: list(s) for i, s in sorted(scores.items())},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else "")
    parser.add_argument("name", help="name of the report")
    parser.add_argument("runs", nargs="+", help="run directories under evals/results/answers")
    args = parser.parse_args()
    report = {}
    for run in args.runs:
        lines = (RESULTS / run / "answers.jsonl").read_text(encoding="utf-8").splitlines()
        report[run] = score_run([json.loads(x) for x in lines])
        r = report[run]
        print(f"{run}: {r['confirmed']}/{r['figures']} confirmed ({r['share']})")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{args.name}.json"
    out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
