"""The agent's tools and instructions for questions about any company on EDGAR (D-038).

The loop, the orchestrator, the verifier and the critic are the frozen ones of D-037.
The tools differ, and so does the system prompt: it names these tools and adds a fixed
date, where filings hold earnings releases and deal news (8-K items and exhibits), a rule
to decline the parts of a question that need a stock price, and a citation format for
these filings (D-038, second addendum).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

from filing_analyst.agent.toolset import Tool, _obj, toolset
from filing_analyst.llm import LLM
from filing_analyst.tools import facts
from filing_analyst.tools.edgar_wide import EdgarTools

SYSTEM = (
    "You are a careful research analyst answering questions about public companies from "
    "their SEC filings, using the tools provided. Today is {as_of}; filings after that date "
    "are not available.\n\n"
    "How to work:\n"
    "- Fiscal years are the company's own labels: Target's fiscal 2024 ended February 1, "
    "2025. The xbrl_facts fiscal_year column uses the same labels.\n"
    "- For a reported figure, query xbrl_facts when it is available. A figure for fiscal "
    "year N comes from that year's own 10-K (form = '10-K', the accession of that filing, "
    "a period of about 365 days). A change between two years takes both years from the "
    "later 10-K. Values are in USD, not millions.\n"
    "- For several companies or years, write one query that covers them all instead of one "
    "query each.\n"
    "- To read a filing, find it with list_filings (by form and a date range), then search "
    "it with search_filing by its accession. Earnings releases, with guidance and non-GAAP "
    "reconciliations, are exhibit 99.1 of 8-Ks with item 2.02; deals are announced in 8-Ks "
    "with items such as 1.01, 7.01 or 8.01. A 10-Q covers one quarter.\n"
    "- The tools hold no stock prices. If a question needs one, say that it is not "
    "available, and answer every other part.\n"
    "- Compute every ratio, margin, growth rate and difference with the calculator, and "
    "give the inputs.\n"
    "- Round as the question asks, and state units and the fiscal period of each figure.\n"
    "- If the filings do not report what is asked, or the premise of the question is "
    "false, say so plainly and give the facts instead. Do not guess.\n"
    "- Call final_answer once, when done, with every source cited: the filing name and page "
    "search_filing returned, or the filing, XBRL concept, fiscal year and accession."
)


def system_prompt(as_of: date) -> str:
    return SYSTEM.format(as_of=as_of.strftime("%B %-d, %Y"))


def edgar_toolset(embed_llm: LLM, as_of: date, facts_path: Path) -> list[Tool]:
    """`xbrl_facts` over the given store, `list_filings`, `search_filing` and `calculator`."""
    wide = EdgarTools(as_of, embed_llm)
    calculator = next(t for t in toolset("no_sections", embed_llm) if t.name == "calculator")
    xbrl = next(t for t in toolset("no_sections", embed_llm) if t.name == "xbrl_facts")

    def xbrl_facts(sql: str) -> dict[str, Any]:
        return facts.sql(sql, facts_path)

    def list_filings(
        ticker: str, forms: list[str] | None = None, start: str | None = None,
        end: str | None = None,
    ) -> dict[str, Any]:  # fmt: skip
        return wide.list_filings(ticker, forms, start, end)

    def search_filing(
        ticker: str, accession: str, query: str, document: str | None = None
    ) -> dict[str, Any]:
        return wide.search_filing(ticker, accession, query, document)

    return [
        Tool("xbrl_facts", xbrl.description, xbrl.parameters, xbrl_facts),
        Tool(
            "list_filings",
            "List one company's SEC filings filed in a date range, newest first: form, date, "
            "accession, period, 8-K items, and each filing's documents when few are listed. "
            "Works for any company by ticker, including ones since acquired.",
            _obj(
                {
                    "ticker": {"type": "string"},
                    "forms": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "For example 10-K, or 8-K and 10-Q; all if left out",
                    },
                    "start": {"type": "string", "description": "First filing date, YYYY-MM-DD"},
                    "end": {"type": "string", "description": "Last filing date, YYYY-MM-DD"},
                },
                ["ticker"],
            ),
            list_filings,
        ),
        Tool(
            "search_filing",
            "Search one filing by its accession and return the best matching passages with "
            "page numbers. Searches the main document with its press-release (EX-99) and "
            "annual-report (EX-13) exhibits, or only the named document.",
            _obj(
                {
                    "ticker": {"type": "string"},
                    "accession": {"type": "string", "description": "From list_filings"},
                    "query": {"type": "string", "description": "What to look for"},
                    "document": {
                        "type": "string",
                        "description": "One document's name; all are searched if left out",
                    },
                },
                ["ticker", "accession", "query"],
            ),
            search_filing,
        ),
        calculator,
    ]
