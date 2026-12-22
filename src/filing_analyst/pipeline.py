"""Retrieval as evaluated in v2: route, then dense search within a word budget.

    question -> route to the filings of the company and fiscal year it names
             -> dense search over 256-word chunks, top 50 (the query may have
                finance abbreviations spelled out, D-026)
             -> chunks in rank order up to 4,000 words

The eval runner's retrieval setting (evals/answers.py, `context = "retrieval"`) goes
through `Retriever` and answers with generate/answer.py. The agent's `search_filing`
tool uses the same index settings, depth and budget rule within one filing, with a
budget of its own (D-011 to D-018, D-034).
"""

from __future__ import annotations

import threading
from dataclasses import dataclass

import numpy as np

from filing_analyst.config import get_settings
from filing_analyst.generate.answer import Excerpt
from filing_analyst.ingest.chunk import Chunk
from filing_analyst.llm import LLM
from filing_analyst.retrieve.index import Index, IndexConfig
from filing_analyst.retrieve.route import Level, Router
from filing_analyst.retrieve.search import dense_search
from filing_analyst.retrieve.store import companies, get_index, make_router

DEPTH = 50  # chunks retrieved before the word budget is applied
WORD_BUDGET = 4000  # D-018: the 2,000-word budget lost answers to missing context (D-025)
ROUTING: Level = "company_year"  # D-013


def index_config() -> IndexConfig:
    """The final index: 256-word chunks with a filing header (D-011), finance BM25 analyzer."""
    s = get_settings()
    return IndexConfig(256, 0, True, s.embedding_model, s.embedding_dim, "finance")


def within_budget(chunks: list[Chunk], word_budget: int) -> list[Chunk]:
    """Chunks in rank order until the next one would exceed the word budget.

    The first chunk is always kept, even if it alone exceeds the budget, so a
    retrieval run never sends an empty context. Stops at the first chunk that
    doesn't fit rather than skipping it, so the context is a rank prefix.
    """
    out: list[Chunk] = []
    used = 0
    for chunk in chunks:
        if out and used + chunk.n_words > word_budget:
            break
        out.append(chunk)
        used += chunk.n_words
    return out


def by_company(docs: set[str] | None, companies: dict[str, str]) -> list[set[str] | None]:
    """The routed filings, one set per company in name order; all of them if none is named."""
    if docs is None:
        return [None]
    groups: dict[str, set[str]] = {}
    for doc in docs:
        groups.setdefault(companies.get(doc, ""), set()).add(doc)
    return [groups[name] for name in sorted(groups)]


@dataclass
class Retrieval:
    excerpts: list[Excerpt]
    filings: set[str] | None  # what routing allowed; None means every filing


class Retriever:
    """Routed dense retrieval over one corpus scope.

    The index loads on first use, once, even when questions arrive on many
    threads. A missing index is built, which embeds the whole corpus.
    """

    def __init__(self, llm: LLM, scope: str) -> None:
        self.llm = llm
        self.scope = scope
        self.companies = companies(scope)
        self._loaded: tuple[Index, Router] | None = None
        self._lock = threading.Lock()

    def load(self) -> tuple[Index, Router]:
        with self._lock:
            if self._loaded is None:
                config = index_config()
                index, _ = get_index(config, self.scope, self.llm)
                self._loaded = (index, make_router(index))
            return self._loaded

    def excerpt(self, chunk: Chunk) -> Excerpt:
        return Excerpt(
            chunk.doc_name, self.companies.get(chunk.doc_name, ""), chunk.page, chunk.text
        )

    def retrieve(
        self,
        question: str,
        word_budget: int = WORD_BUDGET,
        query: str | None = None,
        per_company: bool = False,
    ) -> Retrieval:
        """Chunks for `query` (default: the question). Routing always reads the question
        as asked, so a query rewrite can't change which filings are searched. With
        `per_company`, each company the question names gets the whole word budget (D-051)."""
        s = get_settings()
        index, router = self.load()
        [vector] = self.llm.embed(
            [query or question],
            model=s.embedding_model,
            task_type="RETRIEVAL_QUERY",
            dim=s.embedding_dim,
        )
        docs = router.route(question, ROUTING)
        chunks: list[Chunk] = []
        for group in by_company(docs, self.companies) if per_company else [docs]:
            hits = dense_search(
                index, np.asarray(vector, dtype=np.float32), DEPTH, index.doc_mask(group)
            )
            chunks += within_budget([index.chunks[i] for i in hits], word_budget)
        return Retrieval([self.excerpt(c) for c in chunks], docs)
