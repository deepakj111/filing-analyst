"""Tools that reach any company on EDGAR, for the Finance Agent Benchmark questions (D-038).

The analyst tools work over a fixed corpus of 33 companies. These take any ticker:
- `list_filings`: a company's filings in a date range, with 8-K items and documents;
- `search_filing`: search one filing (its main document plus its press-release and
  annual-report exhibits) by meaning, with page numbers, using the same index and
  settings as the analyst `search_filing`.

Filings filed after `as_of` are never listed, so a later re-run sees the same filings.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from filing_analyst.config import get_settings
from filing_analyst.ingest.html import load_or_parse_html
from filing_analyst.ingest.pdf import Page
from filing_analyst.llm import LLM
from filing_analyst.tools import edgar, filings, search

# Companies no longer in SEC's ticker list (acquired, taken private or renamed). Each CIK
# was found with EDGAR full-text search and checked against the company name in SEC's
# submissions file (D-038).
DELISTED = {
    "EA": edgar.CompanyId("EA", "0000712515", "ELECTRONIC ARTS INC."),
    "GTLS": edgar.CompanyId("GTLS", "0000892553", "CHART INDUSTRIES INC"),
    "SGEN": edgar.CompanyId("SGEN", "0001060736", "Seagen Inc."),
    "SKYT": edgar.CompanyId("SKYT", "0001819974", "SkyWater Technology, Inc"),
    "VSCO": edgar.CompanyId("VSCO", "0001856437", "Victoria's Secret & Co."),
}
MAX_LISTED = 40  # filings returned by one call, newest first
WITH_DOCUMENTS = 12  # list each filing's documents when at most this many are returned
# Documents searched with a filing: its main document and these exhibit types.
SEARCHED_TYPES = ("EX-99", "EX-13")
INDEX_PAGES = ("index.htm", "index.html")  # the filing's own index page, not a document


def company(ticker: str) -> edgar.CompanyId:
    ticker = ticker.strip().upper()
    if ticker in DELISTED:
        return DELISTED[ticker]
    return edgar.company(ticker)


@dataclass(frozen=True)
class EdgarTools:
    as_of: date
    llm: LLM

    def list_filings(
        self,
        ticker: str,
        forms: list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> dict[str, Any]:
        ident = company(ticker)
        first = date.fromisoformat(start) if start else date(2000, 1, 1)
        last = min(date.fromisoformat(end), self.as_of) if end else self.as_of
        wanted = {f.upper() for f in forms} if forms else None
        found = [
            f for f in edgar.filings(ident.cik)
            if first <= f.filed <= last and (wanted is None or f.form.upper() in wanted)
        ]  # fmt: skip
        found = sorted(found, key=lambda f: (f.filed, f.accession), reverse=True)
        shown = found[:MAX_LISTED]
        rows = []
        for f in shown:
            row: dict[str, Any] = {
                "form": f.form, "filed": str(f.filed), "accession": f.accession,
                "period": str(f.report_date) if f.report_date else None,
            }  # fmt: skip
            if f.items:
                row["items"] = list(f.items)
            if len(shown) <= WITH_DOCUMENTS:
                row["documents"] = [
                    {"name": name, "type": kind}
                    for name, kind in edgar.filing_documents(ident.cik, f.accession)
                    if name.endswith((".htm", ".html")) and not name.endswith(INDEX_PAGES)
                ]
            rows.append(row)
        out: dict[str, Any] = {"ticker": ident.ticker, "company": ident.name, "filings": rows}
        if len(found) > len(shown):
            out["note"] = f"{len(found)} filings match; the newest {len(shown)} are shown"
        return out

    def search_filing(
        self, ticker: str, accession: str, query: str, document: str | None = None
    ) -> dict[str, Any]:
        ident = company(ticker)
        listed = {f.accession: f for f in edgar.filings(ident.cik)}
        filing = listed.get(accession.strip())
        if filing is None or filing.filed > self.as_of:
            raise LookupError(f"{ident.ticker} has no filing {accession!r}; use list_filings")
        docs = searched_documents(ident.cik, filing, document)
        pages = filing_pages(ident, filing.accession, docs)
        doc_name = f"{ident.ticker}_{filing.form.replace('/', '')}_{filing.accession}"
        if document:
            doc_name += f"_{document}"
        result = search.search_document(doc_name, ident.name, pages, query, llm=self.llm)
        return {**result, "form": filing.form, "filed": str(filing.filed),
                "accession": filing.accession, "documents": docs}  # fmt: skip


def searched_documents(cik: str, filing: edgar.Filing, document: str | None) -> list[str]:
    """The documents searched: the one asked for, else the main document and its press
    release and annual-report exhibits."""
    listed = edgar.filing_documents(cik, filing.accession)
    html = [(n, k) for n, k in listed if n.endswith((".htm", ".html"))
            and not n.endswith(INDEX_PAGES)]  # fmt: skip
    if document:
        if document not in {n for n, _ in html}:
            names = ", ".join(n for n, _ in html)
            raise LookupError(f"no document {document!r} in this filing; it has: {names}")
        return [document]
    docs = [filing.primary_document] if filing.primary_document.endswith((".htm", ".html")) else []
    docs += [n for n, k in html if k.startswith(SEARCHED_TYPES) and n not in docs]
    if not docs:
        raise LookupError("this filing has no HTML document to search")
    return docs


def filing_pages(ident: edgar.CompanyId, accession: str, docs: list[str]) -> list[Page]:
    """The documents' pages, numbered on from one document to the next."""
    folder = get_settings().data_dir / "filings" / ident.ticker
    out: list[Page] = []
    for name in docs:
        path = filings.save(folder, ident.cik, accession, name)
        doc = load_or_parse_html(path, folder.parent / "parsed")
        out += [Page(len(out) + p.index, p.text) for p in doc]
    return out


def pages_of(doc_name: str) -> list[str]:
    """The pages a `search_filing` result cites, by its filing name (for the verifier)."""
    ticker, _form, accession, *document = doc_name.split("_", 3)
    ident = company(ticker)
    filing = next(f for f in edgar.filings(ident.cik) if f.accession == accession)
    docs = searched_documents(ident.cik, filing, document[0] if document else None)
    return [p.text for p in filing_pages(ident, accession, docs)]
