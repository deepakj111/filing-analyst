"""HTTP API over the frozen final agent (D-037, D-039).

    uv run uvicorn filing_analyst.api:app --port 8000

- POST /ask      {"question": "..."}
- POST /compare  {"tickers": [...], "ratio": "...", "fiscal_year": N, "highest": true}
- POST /screen   {"tickers": [...], "ratio": "...", "from_year": N, "to_year": N + 1}
- POST /ratios   {"tickers": [...], "ratio": "...", "fiscal_years": [...]}: a table, no model
- GET  /companies, /metrics, /examples: what the service covers
- GET  /health   the mode and the corpus

Every answer carries a status, its page and XBRL citations, the calculations, the
verifier's result, the critic's verdict, the steps, tokens, an estimated cost and the trace.
`/compare` and `/screen` write their question with the analyst set's own wording, so a
request with the set's companies and years is the evaluated question.

`/ratios` reads the same ratios from the XBRL store without a model (D-050), so it answers
for any covered company and year, in replay mode too.

The agent is built by the same function the eval runner uses (`agent.final`), so the
service runs the configuration that was tested. It covers the analyst set's companies:
their XBRL facts and their 10-Ks for fiscal 2023 to 2026.

The service is stateless: no sessions and nothing stored about callers. It has no
authentication; it is meant to run locally or behind a gateway that adds it.

Settings come from the environment (config.py):
- FILING_ANALYST_API_OFFLINE: replay mode. Answers come only from the response cache, so
  the demo runs with no cloud credentials, and a question never asked before gets a 503.
- FILING_ANALYST_API_NAMESPACE: the cache namespace for the agent's turns. The analyst
  test run's namespace (`answers:analyst_test:agent_verify:r0`) replays its answers.

Live requests run at most `max_concurrency` questions at a time per process; a request
that can't start within a minute gets a 503. Replay requests never call out, so they
aren't capped. In live mode every turn is also written to the response cache.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, HTTPException
from google.auth.exceptions import GoogleAuthError
from google.genai import errors
from pydantic import BaseModel, Field, StringConstraints, model_validator

from filing_analyst.agent import loop as agent_loop
from filing_analyst.agent.final import FINAL, run_setup
from filing_analyst.agent.loop import MIN_ANSWER_CHARS, AgentResult
from filing_analyst.agent.orchestrator import MAX_COMPANIES
from filing_analyst.agent.toolset import Tool, toolset
from filing_analyst.cache import ResponseCache
from filing_analyst.config import get_settings
from filing_analyst.datasets import analyst_corpus, analyst_filings, analyst_set
from filing_analyst.datasets.analyst_questions import RATIOS, peer_question, screen_question
from filing_analyst.evals import faithfulness
from filing_analyst.evals.answers import ContextBuilder, estimate_cost, verifier
from filing_analyst.evals.faithfulness import check_row, verifier_fact_values
from filing_analyst.llm import LLM, TIMEOUT_ERRORS, TRANSPORT_ERRORS, CacheMissError
from filing_analyst.tools import calc, cited, edgar, ratios

logger = logging.getLogger("filing_analyst.api")

# A failed login to the provider ends a request the same way a dropped connection does.
CONNECTION_ERRORS: tuple[type[BaseException], ...] = (*TRANSPORT_ERRORS, GoogleAuthError)

NO_ANSWER = (
    "No answer: the agent did not reach one within its limits. Try a narrower question, "
    "for example one company or one fiscal year."
)

# Test questions whose live run had a model turn the cache did not store, so replay
# cannot serve them (D-039). The replay check confirms these are exactly the misses.
UNREPLAYABLE = frozenset({
    "analyst_peer_011", "analyst_peer_013", "analyst_peer_021", "analyst_peer_026",
    "analyst_screen_003", "analyst_screen_006", "analyst_screen_009", "analyst_screen_010",
})  # fmt: skip

Ratio = Literal[tuple(RATIOS)]  # type: ignore[valid-type]
Ticker = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, min_length=1,
                                          max_length=10)]  # fmt: skip


class AskRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3,
                                               max_length=1000)]  # fmt: skip


class CompareRequest(BaseModel):
    tickers: list[Ticker] = Field(min_length=2, max_length=MAX_COMPANIES)
    ratio: Ratio  # type: ignore[valid-type]
    fiscal_year: int = Field(ge=2000, le=2100, description="the companies' own fiscal-year labels")
    highest: bool = Field(True, description="false asks which had the lowest value")


class ScreenRequest(BaseModel):
    # The orchestrator splits at most MAX_COMPANIES; past that, one 6-step agent would
    # get the whole list, a setup the evaluation never ran.
    tickers: list[Ticker] = Field(min_length=2, max_length=MAX_COMPANIES)
    ratio: Ratio  # type: ignore[valid-type]
    from_year: int = Field(ge=2000, le=2100)
    to_year: int = Field(ge=2000, le=2100)

    @model_validator(mode="after")
    def years_in_order(self) -> ScreenRequest:
        if self.to_year <= self.from_year:
            raise ValueError("to_year must be after from_year")
        return self


class RatiosRequest(BaseModel):
    tickers: list[Ticker] = Field(min_length=1, max_length=MAX_COMPANIES)
    ratio: Ratio  # type: ignore[valid-type]
    fiscal_years: list[Annotated[int, Field(ge=2000, le=2100)]] = Field(min_length=1, max_length=5)


class RatioInput(BaseModel):
    metric: str
    concept: str
    value: float = Field(description="USD")
    period_end: str
    accession: str
    url: str = Field(description="the filing's index page on EDGAR")


class RatioCell(BaseModel):
    ticker: str
    company: str
    fiscal_year: int
    value: float | None
    inputs: list[RatioInput]
    missing: str = Field(description="why there is no value; empty when there is one")


class RatiosResponse(BaseModel):
    ratio: str
    unit: str = Field(description="percent or USD")
    cells: list[RatioCell]
    year_ends_apart_days: int = Field(
        description="the widest gap between companies' year ends for one label, when over a quarter"
    )


class PageCitation(BaseModel):
    filing: str
    company: str
    page: int = Field(description="1-based page in the filing as parsed")
    url: str | None = Field(description="the filing's index page on EDGAR")
    text: str = Field(description="the page's text; empty for a filing outside the corpus")


class ReportedValue(BaseModel):
    concept: str
    value: float
    unit: str
    fiscal_year: int
    period_end: str
    url: str | None = Field(description="the filing's index page on EDGAR")


class FactCitation(BaseModel):
    filing: str
    fact: str = Field(description="the XBRL concept, fiscal year and accession, as cited")
    reported: list[ReportedValue] = Field(
        description="what the XBRL store holds for it; empty when it names no tagged fact (D-052)"
    )


class Calculation(BaseModel):
    expression: str
    inputs: dict[str, float]
    result: float | None
    steps: list[str]
    error: str | None = None
    worker: str | None = Field(None, description="the company a worker researched")


class VerifierResult(BaseModel):
    figures: int = Field(description="figures the final answer states")
    unconfirmed: list[str] = Field(description="figures nothing the answer cites confirms")
    too_round: list[str] = Field(
        description="figures written to fewer than 3 significant digits: a match on a cited "
        "page may be chance, so their confirmation means little (D-046)"
    )
    sent_back: list[str] = Field(description="figures the verifier returned during the run")


class CriticResult(BaseModel):
    verdict: str | None
    revised: bool
    problem: str


class Usage(BaseModel):
    input_tokens: int
    output_tokens: int
    cost_usd: float = Field(description="an estimate from list prices")
    model_seconds: float = Field(description="the model's recorded time; in replay, the live run's")


class AnswerResponse(BaseModel):
    question: str
    status: Literal["answered", "declined", "no_answer"]
    answer: str
    answerable: bool
    parse_failed: bool
    companies: list[str] = Field(description="the companies the orchestrator split it by")
    citations: list[PageCitation]
    facts: list[FactCitation]
    calculations: list[Calculation]
    verifier: VerifierResult
    critic: CriticResult | None
    steps: int
    tool_calls: int
    stopped: str
    usage: Usage
    model: str
    replay: bool
    trace: list[dict[str, Any]]


class Company(BaseModel):
    ticker: str
    name: str
    sector: str
    peer_group: str


class Metric(BaseModel):
    key: str
    label: str
    unit: str


class Example(BaseModel):
    id: str
    type: str
    question: str
    endpoint: Literal["/ask", "/compare", "/screen"]
    request: dict[str, Any] = Field(description="the body that asks this question there")


class Health(BaseModel):
    status: str
    replay: bool
    namespace: str
    companies: int
    filings: int


@dataclass
class Service:
    gen_llm: LLM
    contexts: ContextBuilder
    tools: list[Tool]
    model: str

    def run(self, question: str) -> AgentResult:
        return run_setup(FINAL, self.gen_llm, question, self.tools, verifier(self.contexts))


@lru_cache(maxsize=1)
def get_service() -> Service:
    s = get_settings()
    cache = ResponseCache(s.cache_path, read_only=s.api_offline)
    if s.api_offline and not cache.has_namespace(s.api_namespace):
        # Otherwise the service would start healthy and answer every question with a 503.
        raise RuntimeError(f"the response cache holds nothing for {s.api_namespace!r}")
    embed_llm = LLM(cache=cache, namespace="embeddings", offline=s.api_offline)
    gen_llm = LLM(cache=cache, namespace=s.api_namespace, offline=s.api_offline)
    return Service(
        gen_llm=gen_llm,
        contexts=ContextBuilder(embed_llm, "analyst"),
        tools=toolset(FINAL.tools, embed_llm),
        model=FINAL.model or s.generation_model,
    )


async def current_service() -> Service:
    """Async, so `/health` answers while live questions hold every worker thread."""
    return get_service()


ServiceDep = Annotated[Service, Depends(current_service)]
LIVE_SLOT_WAIT_S = 60.0


@lru_cache(maxsize=1)
def live_slots() -> threading.BoundedSemaphore:
    return threading.BoundedSemaphore(get_settings().max_concurrency)


@lru_cache(maxsize=1)
def companies() -> dict[str, Company]:
    return {
        c.ticker: Company(ticker=c.ticker, name=c.name, sector=c.sector, peer_group=c.peer_group)
        for c in analyst_filings.companies()
    }


@lru_cache(maxsize=1)
def ciks() -> dict[str, str]:
    return {c.ticker: c.cik for c in analyst_filings.companies()}


@lru_cache(maxsize=1)
def filing_urls() -> dict[str, str]:
    """Each corpus filing's index page on EDGAR, which lists its documents. The index URL
    follows from the CIK and accession alone, so no request is needed to build it."""
    cik = ciks()
    out = {}
    for doc in analyst_corpus.documents():
        ticker = doc.doc_name.split("_")[0]
        if ticker in cik:
            out[doc.doc_name] = edgar.archive_url(
                cik[ticker], doc.accession, f"{doc.accession}-index.htm"
            )
    return out


def configure_logging() -> None:
    """uvicorn sets up only its own loggers; without a handler, request lines are dropped.
    The verifier's fact look-up logs its time-outs (D-041) the same way."""
    for log in (logger, faithfulness.logger, agent_loop.logger):
        if not log.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter("%(levelname)s:     %(name)s %(message)s"))
            log.addHandler(handler)
            log.setLevel(logging.INFO)
            log.propagate = False


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    get_service()
    live_slots()  # made once, before two first requests can race to make it
    companies()
    filing_urls()  # fail at startup, not on the first request, if the corpus is missing
    yield


app = FastAPI(title="filing-analyst", version="2.2.0", lifespan=lifespan)


def status_of(text: str, answerable: bool) -> Literal["answered", "declined", "no_answer"]:
    """An answer under MIN_ANSWER_CHARS is no answer (D-039): the API never shows an empty one."""
    if len(text.strip()) < MIN_ANSWER_CHARS:
        return "no_answer"
    return "answered" if answerable else "declined"


def calculations(trace: list[dict[str, Any]]) -> list[Calculation]:
    """The calculator calls of the run, re-run (the calculator is deterministic)."""
    out = []
    for t in trace:
        if t.get("tool") != "calculator":
            continue
        args = t.get("args") or {}
        expression = str(args.get("expression", ""))
        raw = args.get("inputs")  # as the model wrote it, so not always an object
        items = raw.items() if isinstance(raw, dict) else ()
        inputs = {str(k): v for k, v in items if isinstance(v, (int, float))}
        try:
            r = calc.calculate(expression, inputs)
            out.append(Calculation(expression=expression, inputs=inputs, result=r.get("result"),
                                   steps=r.get("steps", []), error=r.get("error"),
                                   worker=t.get("worker")))  # fmt: skip
        except Exception as exc:  # the model saw the same error during the run
            out.append(Calculation(expression=expression, inputs=inputs, result=None, steps=[],
                                   error=f"{type(exc).__name__}: {exc}"[:300],
                                   worker=t.get("worker")))  # fmt: skip
    return out


def reported_values(filing: str, fact: str) -> list[ReportedValue]:
    """The stored rows a cited fact names, each linked to its filing."""
    accession = {d.doc_name: d.accession for d in analyst_corpus.documents()}.get(filing)
    cik = ciks().get(filing.split("_")[0])
    return [
        ReportedValue(
            concept=r.concept, value=r.value, unit=r.unit, fiscal_year=r.fiscal_year,
            period_end=r.period_end,
            url=edgar.archive_url(cik, r.accession, f"{r.accession}-index.htm") if cik else None,
        )
        for r in cited.stored(accession, fact)
    ]  # fmt: skip


def respond(service: Service, question: str, result: AgentResult) -> AnswerResponse:
    answer = result.answer
    status = status_of(answer.text, answer.answerable)
    page_text = service.contexts.pages
    urls = filing_urls()
    names = service.contexts.companies

    def text_of(doc: str, page: int) -> str:
        try:
            pages = page_text(doc)
        except (KeyError, FileNotFoundError):  # a cited filing outside the corpus
            return ""
        return pages[page] if 0 <= page < len(pages) else ""

    cited_pages = list(dict.fromkeys(answer.cited_pages))
    stated, missing = check_row(
        {"answer": answer.text, "cited_pages": cited_pages, "cited_facts": answer.cited_facts},
        text_of,
        # Named here so tests can replace it: it reads the XBRL files under data/. A look-up
        # that times out leaves its figures unconfirmed (D-041).
        verifier_fact_values,
    )
    sent_back = [f for t in result.trace if "worker" not in t for f in (t.get("verify") or [])]
    critic = next((t for t in result.trace if "critic" in t), None)
    naming = next((t for t in result.trace if t.get("step") == 0 and "companies" in t), None)
    return AnswerResponse(
        question=question,
        status=status,
        answer=answer.text if status != "no_answer" else NO_ANSWER,
        answerable=answer.answerable and status != "no_answer",
        parse_failed=answer.parse_failed,
        companies=list(naming["companies"]) if naming else [],
        citations=[
            PageCitation(
                filing=doc,
                company=names.get(doc, ""),
                page=page + 1,
                url=urls.get(doc),
                text=text_of(doc, page),
            )
            for doc, page in cited_pages
        ],
        facts=[
            FactCitation(filing=f, fact=fact, reported=reported_values(f, fact))
            for f, fact in dict.fromkeys(answer.cited_facts)
        ],
        calculations=calculations(result.trace),
        verifier=VerifierResult(
            figures=len(stated),
            unconfirmed=[f.text for f in missing],
            too_round=[f.text for f in stated if not f.checkable],
            sent_back=sent_back,
        ),
        critic=None
        if critic is None
        else CriticResult(
            verdict=critic.get("critic"),
            revised=bool(critic.get("revised")),
            problem=str(critic.get("problem") or ""),
        ),
        steps=result.steps,
        tool_calls=result.tool_calls,
        stopped=result.stopped,
        usage=Usage(
            input_tokens=answer.input_tokens,
            output_tokens=answer.output_tokens,
            cost_usd=round(
                estimate_cost(service.model, answer.input_tokens, answer.output_tokens), 4
            ),
            model_seconds=answer.latency_s or 0.0,
        ),
        model=service.model,
        replay=service.gen_llm.offline,
        trace=result.trace,
    )


def answer(service: Service, question: str) -> AnswerResponse:
    live = not service.gen_llm.offline
    if live and not live_slots().acquire(timeout=LIVE_SLOT_WAIT_S):
        raise HTTPException(503, "busy: too many requests in progress; try again")
    try:
        result = service.run(question)
    except CacheMissError as exc:
        raise HTTPException(
            503, "replay mode: only questions already in the response cache can be answered"
        ) from exc
    except errors.APIError as exc:
        logger.warning("model provider error: %s", exc)
        raise HTTPException(502, "the model provider returned an error; try again") from exc
    except TIMEOUT_ERRORS as exc:
        logger.warning("model provider timed out: %s", type(exc).__name__)
        raise HTTPException(504, "the model provider timed out; try again") from exc
    except CONNECTION_ERRORS as exc:
        logger.warning("model provider connection failed: %s", type(exc).__name__)
        raise HTTPException(502, "could not reach the model provider; try again") from exc
    finally:
        if live:
            live_slots().release()
    body = respond(service, question, result)
    # Counts only: question text is not logged.
    logger.info(
        "answer chars=%d status=%s steps=%d citations=%d facts=%d unconfirmed=%d model_s=%.1f",
        len(question), body.status, body.steps, len(body.citations), len(body.facts),
        len(body.verifier.unconfirmed), body.usage.model_seconds,
    )  # fmt: skip
    return body


def names_for(tickers: list[str]) -> list[str]:
    known = companies()
    unknown = [t for t in tickers if t not in known]
    if unknown:
        raise HTTPException(422, f"not in the corpus: {', '.join(unknown)}; see GET /companies")
    if len(set(tickers)) != len(tickers):
        raise HTTPException(422, "each ticker once")
    return [known[t].name for t in tickers]


@app.get("/health")
async def health(service: ServiceDep) -> Health:
    return Health(
        status="ok",
        replay=service.gen_llm.offline,
        namespace=service.gen_llm.namespace,
        companies=len(companies()),
        filings=len(filing_urls()),
    )


@app.get("/companies")
def list_companies() -> list[Company]:
    return list(companies().values())


@app.get("/metrics")
def list_metrics() -> list[Metric]:
    return [Metric(key=k, label=r.label, unit=r.unit) for k, r in RATIOS.items()]


@app.get("/examples")
def examples(service: ServiceDep) -> list[Example]:
    """The analyst test questions; in replay mode, those the cache can serve."""
    skip = UNREPLAYABLE if service.gen_llm.offline else frozenset()
    return [example(q) for q in analyst_set.for_split("test") if q["id"] not in skip]


def example(q: dict[str, Any]) -> Example:
    """A test question, with the /compare or /screen body that asks it word for word."""
    text, kind = q["question"], q["type"]
    ratio = next((k for k, r in RATIOS.items() if r.label in text), None)
    if kind == "peer" and ratio is not None:
        body = {"tickers": q["tickers"], "ratio": ratio, "fiscal_year": q["fiscal_years"][0],
                "highest": " had the highest " in text}  # fmt: skip
        return Example(id=q["id"], type=kind, question=text, endpoint="/compare", request=body)
    if kind == "screen" and ratio is not None:
        y0, y1 = q["fiscal_years"]
        body = {"tickers": q["tickers"], "ratio": ratio, "from_year": y0, "to_year": y1}
        return Example(id=q["id"], type=kind, question=text, endpoint="/screen", request=body)
    return Example(
        id=q["id"], type=kind, question=text, endpoint="/ask", request={"question": text}
    )


@app.post("/ask")
def ask(request: AskRequest, service: ServiceDep) -> AnswerResponse:
    return answer(service, request.question)


@app.post("/compare")
def compare(request: CompareRequest, service: ServiceDep) -> AnswerResponse:
    names = names_for(request.tickers)
    return answer(service, peer_question(names, request.ratio, request.fiscal_year,
                                         request.highest))  # fmt: skip


@app.post("/screen")
def screen(request: ScreenRequest, service: ServiceDep) -> AnswerResponse:
    names = names_for(request.tickers)
    return answer(service, screen_question(names, request.ratio, request.from_year,
                                           request.to_year))  # fmt: skip


@app.post("/ratios")
def ratio_table(request: RatiosRequest) -> RatiosResponse:
    names = dict(zip(request.tickers, names_for(request.tickers), strict=True))
    cells = ratios.table(request.tickers, request.ratio, sorted(set(request.fiscal_years)))
    return RatiosResponse(
        ratio=RATIOS[request.ratio].label,
        unit=RATIOS[request.ratio].unit,
        cells=[
            RatioCell(
                ticker=c.ticker, company=names[c.ticker], fiscal_year=c.fiscal_year,
                value=c.value, missing=c.missing,
                inputs=[
                    RatioInput(
                        metric=i.metric, concept=i.concept, value=i.value,
                        period_end=i.period_end, accession=i.accession,
                        url=edgar.archive_url(
                            ciks()[c.ticker], i.accession, f"{i.accession}-index.htm"
                        ),
                    )
                    for i in c.inputs
                ],
            )
            for c in cells
        ],
        year_ends_apart_days=ratios.misaligned(cells),
    )  # fmt: skip
