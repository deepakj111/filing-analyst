"""The HTTP API over the final agent: request validation, the response, and error mapping.

The agent is replaced by a fake service that returns a fixed `AgentResult`, so what the
API adds (status, citations, calculations, the verifier's check, the question wording
of /compare and /screen) runs as in production.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import httpx2
import pytest
from fastapi.testclient import TestClient
from google.auth.exceptions import RefreshError
from google.genai import errors

from filing_analyst import api
from filing_analyst.agent.final import FINAL, AgentSetup
from filing_analyst.agent.loop import AgentResult, run_agent
from filing_analyst.cache import ResponseCache
from filing_analyst.evals import answers, faithfulness
from filing_analyst.generate.answer import Answer
from filing_analyst.llm import CacheMissError, Step
from filing_analyst.tools import facts
from filing_analyst.tools.cited import StoredFact
from filing_analyst.tools.ratios import Cell, Reported

DOC = "WMT_FY2026_10K"
NUMERIC = [
    json.loads(x) for x in Path("evals/datasets/analyst_numeric.jsonl").read_text().splitlines()
]
PAGES = {DOC: ["cover", "Payments for property and equipment (26,617) (23,783)"]}
URL = "https://www.sec.gov/Archives/edgar/data/104169/000010416926000055/x-index.htm"
TEXT = "Walmart's fiscal 2026 capital expenditures were $26,617 million, up from $23,783 million."
STORED = StoredFact("PaymentsToAcquirePropertyPlantAndEquipment", 26_617e6, "USD", 2026,
                    "2026-01-31", "0000104169-26-000055")  # fmt: skip
TRACE: list[dict[str, Any]] = [
    {"step": 0, "companies": ["Walmart"], "input_tokens": 10, "output_tokens": 2},
    {"step": 1, "tool": "calculator", "args": {"expression": "a - b",
     "inputs": {"a": 26617, "b": 23783}}, "result_chars": 90, "error": False},
    {"step": 2, "calls": ["final_answer"], "input_tokens": 100, "output_tokens": 50},
    {"step": 2, "verify": ["$9 million"], "revised": True},
    {"critic": "ok", "problem": "", "revised": False},
]  # fmt: skip


def result(text: str = TEXT, answerable: bool = True, **kw: Any) -> AgentResult:
    answer = Answer(text, answerable, [], cited_pages=[(DOC, 1), (DOC, 1)],
                    cited_facts=[(DOC, "PaymentsToAcquirePropertyPlantAndEquipment, FY2026")],
                    input_tokens=1_000_000, output_tokens=100_000, latency_s=12.5,
                    **kw)  # fmt: skip
    return AgentResult(answer, [], TRACE, steps=3, tool_calls=1, stopped="answered", flagged=1)


class FakeService:
    def __init__(self, outcome: AgentResult | Exception, offline: bool = True) -> None:
        self.outcome = outcome
        self.asked: list[str] = []
        self.model = "gemini-3.8-flash"
        self.gen_llm = SimpleNamespace(offline=offline, namespace="answers:test")
        self.contexts = SimpleNamespace(pages=lambda doc: PAGES[doc], companies={DOC: "Walmart"})

    def run(self, question: str) -> AgentResult:
        self.asked.append(question)
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


@pytest.fixture(autouse=True)
def _corpus(monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setattr(api, "filing_urls", lambda: {DOC: URL})
    # The XBRL files under data/ are not in the repo, so CI has none; no cited fact confirms.
    monkeypatch.setattr(api, "verifier_fact_values", lambda filing, text: [])
    monkeypatch.setattr(api.cited, "stored", lambda accession, text: [STORED])
    monkeypatch.setattr(api.analyst_corpus, "documents", lambda: ())
    yield
    api.app.dependency_overrides.clear()


def client(
    outcome: AgentResult | Exception, offline: bool = True
) -> tuple[TestClient, FakeService]:
    service = FakeService(outcome, offline)
    api.app.dependency_overrides[api.current_service] = lambda: service
    return TestClient(api.app), service  # not entered as a context: no startup corpus load


def test_ask_returns_the_answer_with_its_sources_steps_and_cost() -> None:
    c, service = client(result())
    r = c.post("/ask", json={"question": "  What was Walmart's FY2026 capex?  "})
    assert r.status_code == 200
    body = r.json()
    assert service.asked == ["What was Walmart's FY2026 capex?"]
    assert (body["status"], body["answer"], body["answerable"]) == ("answered", TEXT, True)
    assert body["companies"] == ["Walmart"]
    assert body["citations"] == [  # cited twice, listed once; pages are 1-based
        {"filing": DOC, "company": "Walmart", "page": 2, "url": URL, "text": PAGES[DOC][1]}
    ]
    assert body["facts"] == [
        {
            "filing": DOC,
            "fact": "PaymentsToAcquirePropertyPlantAndEquipment, FY2026",
            "reported": [
                {
                    "concept": "PaymentsToAcquirePropertyPlantAndEquipment",
                    "value": 26_617e6,
                    "unit": "USD",
                    "fiscal_year": 2026,
                    "period_end": "2026-01-31",
                    "url": URL.replace("x-index", "0000104169-26-000055-index"),
                }
            ],
        }
    ]
    calc = body["calculations"][0]
    assert (calc["result"], calc["error"], calc["inputs"]) == (2834, None, {"a": 26617, "b": 23783})
    assert body["verifier"] == {
        "figures": 2, "unconfirmed": [], "too_round": [], "sent_back": ["$9 million"]
    }  # fmt: skip
    assert body["critic"] == {"verdict": "ok", "revised": False, "problem": ""}
    assert body["usage"]["cost_usd"] > 0 and body["usage"]["model_seconds"] == 12.5
    assert (body["steps"], body["stopped"], body["replay"]) == (3, "answered", True)
    assert body["trace"] == json.loads(json.dumps(TRACE))


def test_a_figure_no_cited_page_holds_is_reported_unconfirmed() -> None:
    c, _ = client(result(TEXT + " Its capex was $30,000 million in fiscal 2027."))
    body = c.post("/ask", json={"question": "Walmart capex?"}).json()
    assert body["verifier"]["unconfirmed"] == ["$30,000 million"]


def test_a_figure_too_round_to_check_is_listed_apart() -> None:
    """D-046: "$5 billion" matches any printed 5 or 5,0xx; its confirmation means little."""
    c, _ = client(result(TEXT + " Its leases total $5 billion and $5.04 billion."))
    verifier = c.post("/ask", json={"question": "Walmart capex?"}).json()["verifier"]
    assert verifier["too_round"] == ["$5 billion"]
    assert verifier["figures"] == 4


@pytest.mark.parametrize("text", ["", "   ", "dummy", "N/A: not found."])
def test_an_answer_under_25_characters_is_no_answer(text: str) -> None:
    c, _ = client(result(text))
    body = c.post("/ask", json={"question": "Walmart capex?"}).json()
    assert (body["status"], body["answer"], body["answerable"]) == (
        "no_answer",
        api.NO_ANSWER,
        False,
    )


def test_a_decline_is_reported_as_declined() -> None:
    c, _ = client(result("The filings do not report Walmart's capex for fiscal 2031.", False))
    body = c.post("/ask", json={"question": "Walmart capex in fiscal 2031?"}).json()
    assert (body["status"], body["answerable"]) == ("declined", False)


def test_compare_asks_the_analyst_sets_peer_question_word_for_word() -> None:
    first_peer = next(q for q in NUMERIC if q["type"] == "peer")
    ratio = next(k for k, r in api.RATIOS.items() if r.label in first_peer["question"])
    c, service = client(result())
    r = c.post("/compare", json={
        "tickers": [t.lower() for t in first_peer["tickers"]], "ratio": ratio,
        "fiscal_year": first_peer["fiscal_years"][0],
        "highest": "highest" in first_peer["question"],
    })  # fmt: skip
    assert r.status_code == 200
    assert service.asked == [first_peer["question"]] == [r.json()["question"]]


def test_screen_asks_the_analyst_sets_screen_question_word_for_word() -> None:
    first = next(q for q in NUMERIC if q["type"] == "screen")
    ratio = next(k for k, r in api.RATIOS.items() if r.label in first["question"])
    c, service = client(result())
    y0, y1 = first["fiscal_years"]
    r = c.post("/screen", json={"tickers": first["tickers"], "ratio": ratio,
                                "from_year": y0, "to_year": y1})  # fmt: skip
    assert r.status_code == 200 and service.asked == [first["question"]]


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("/compare", {"tickers": ["WMT", "ZZZZ"], "ratio": "net_margin", "fiscal_year": 2024}),
        ("/compare", {"tickers": ["WMT", "WMT"], "ratio": "net_margin", "fiscal_year": 2024}),
        ("/compare", {"tickers": ["WMT"], "ratio": "net_margin", "fiscal_year": 2024}),
        ("/compare", {"tickers": ["WMT", "TGT"], "ratio": "p_e", "fiscal_year": 2024}),
        ("/screen", {"tickers": ["WMT", "TGT"], "ratio": "net_margin", "from_year": 2025,
                     "to_year": 2024}),
        # 13 companies: more than the orchestrator splits.
        ("/screen", {"tickers": ["WMT", "TGT", "COST", "MSFT", "ORCL", "CRM", "NVDA", "AMD",
                                 "INTC", "AAPL", "CSCO", "DELL", "GOOGL"],
                     "ratio": "net_margin", "from_year": 2024, "to_year": 2025}),
    ],
)  # fmt: skip
def test_structured_requests_are_validated(path: str, body: dict[str, Any]) -> None:
    c, service = client(result())
    assert c.post(path, json=body).status_code == 422
    assert service.asked == []


@pytest.mark.parametrize("question", ["", "ab", "   ", "  a  ", "x" * 1001])
def test_questions_are_validated(question: str) -> None:
    c, _ = client(result())
    assert c.post("/ask", json={"question": question}).status_code == 422
    assert c.post("/ask", json={}).status_code == 422


def test_a_cache_miss_in_replay_mode_is_a_503() -> None:
    c, _ = client(CacheMissError("not cached"))
    r = c.post("/ask", json={"question": "Never asked before?"})
    assert r.status_code == 503 and "replay mode" in r.json()["detail"]


def test_a_provider_error_is_a_502() -> None:
    c, _ = client(errors.APIError(400, {"error": {"message": "bad"}}), offline=False)
    assert c.post("/ask", json={"question": "Walmart capex?"}).status_code == 502


def test_a_provider_timeout_is_a_504_and_frees_its_slot() -> None:
    c, _ = client(httpx.ReadTimeout("slow"), offline=False)
    for _ in range(api.get_settings().max_concurrency + 1):  # a leaked slot would block
        assert c.post("/ask", json={"question": "Walmart capex?"}).status_code == 504


def test_examples_in_replay_leave_out_the_unreplayable_questions() -> None:
    c, _ = client(result())
    replayed = {e["id"] for e in c.get("/examples").json()}
    c, _ = client(result(), offline=False)
    live = {e["id"] for e in c.get("/examples").json()}
    assert len(live) == 196 and live - replayed == api.UNREPLAYABLE


def test_each_example_body_asks_its_question_word_for_word() -> None:
    c, service = client(result(), offline=False)
    examples = c.get("/examples").json()
    assert {e["endpoint"] for e in examples} == {"/ask", "/compare", "/screen"}
    for e in examples:
        assert c.post(e["endpoint"], json=e["request"]).status_code == 200
    assert service.asked == [e["question"] for e in examples]


def test_companies_and_metrics_list_what_the_service_covers() -> None:
    c, _ = client(result())
    tickers = [x["ticker"] for x in c.get("/companies").json()]
    assert len(tickers) == 33 and "WMT" in tickers
    assert {m["key"] for m in c.get("/metrics").json()} == set(api.RATIOS)


def test_requests_are_logged_without_the_question(capsys: pytest.CaptureFixture[str]) -> None:
    api.configure_logging()
    c, _ = client(result())
    c.post("/ask", json={"question": "What was Walmart's FY2026 capex?"})
    err = capsys.readouterr().err
    assert "answer chars=32 status=answered steps=3 citations=1 facts=1 unconfirmed=0" in err
    assert "capex" not in err


def test_the_service_runs_the_frozen_final_agent() -> None:
    spec = tomllib.loads(Path("evals/configs/analyst_test.toml").read_text())
    final = next(r for r in spec["run"] if r["name"] == "final")
    assert AgentSetup.from_run(final) == FINAL


def test_replay_check_compares_answer_status_and_sources() -> None:
    from filing_analyst.evals.api_replay import compare

    row = {"answer": TEXT, "answerable_flag": True, "cited_pages": [[DOC, 1], [DOC, 1]],
           "cited_facts": [[DOC, "F"]]}  # fmt: skip
    body = {"status": "answered", "answer": TEXT, "citations": [{"filing": DOC, "page": 2}],
            "facts": [{"filing": DOC, "fact": "F"}]}  # fmt: skip
    assert compare(row, body) == []
    assert compare(row, {**body, "answer": "B", "facts": []}) == ["answer", "facts"]
    assert compare(row, {**body, "citations": [{"filing": DOC, "page": 1}]}) == ["pages"]
    short = {**row, "answer": "dummy"}
    assert compare(short, {**body, "status": "no_answer", "answer": api.NO_ANSWER}) == []


# D-041: a facts look-up that times out in the verifier leaves its figure unconfirmed. The
# accession in the cited fact means no filing under data/ is read to find it.
FACT = "PaymentsToAcquirePropertyPlantAndEquipment 0000104169-26-000055"
EXTRA = "Its capex was $30,000 million in fiscal 2027."  # on no cited page; only the fact holds it


def facts_time_out(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The real verifier look-up, over a `facts.sql` that always times out."""
    queries: list[str] = []

    def sql(query: str, path: Path | None = None) -> dict[str, Any]:
        queries.append(query)
        raise TimeoutError("query stopped after 10 s")

    monkeypatch.setattr(api, "verifier_fact_values", faithfulness.verifier_fact_values)
    monkeypatch.setattr(facts, "sql", sql)
    return queries


def test_a_fact_that_holds_the_figure_confirms_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api, "verifier_fact_values", faithfulness.verifier_fact_values)
    monkeypatch.setattr(facts, "sql", lambda query, path=None: {"rows": [[30_000_000_000.0]]})
    answer = Answer(f"{TEXT} {EXTRA}", True, [], cited_pages=[(DOC, 1)], cited_facts=[(DOC, FACT)])
    c, _ = client(AgentResult(answer, [], []))
    assert (
        c.post("/ask", json={"question": "Walmart capex?"}).json()["verifier"]["unconfirmed"] == []
    )


def test_a_fact_look_up_that_times_out_while_the_response_is_built_leaves_the_figure_unconfirmed(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    queries = facts_time_out(monkeypatch)
    answer = Answer(f"{TEXT} {EXTRA}", True, [], cited_pages=[(DOC, 1)], cited_facts=[(DOC, FACT)])
    c, _ = client(AgentResult(answer, [], []))
    r = c.post("/ask", json={"question": "Walmart capex?"})
    assert r.status_code == 200
    assert r.json()["verifier"] == {
        "figures": 3,
        "unconfirmed": ["$30,000 million"],
        "too_round": [],
        "sent_back": [],
    }
    assert len(queries) == 1
    assert "fact look-up timed out" in caplog.text


class Script:
    """A model that replies in order; the agent loop and its verifier run for real."""

    def __init__(self, *texts: str) -> None:
        self.texts = list(texts)
        self.sent: list[list[dict[str, Any]]] = []

    def chat(self, messages: list[dict[str, Any]], **kw: Any) -> Step:
        self.sent.append(list(messages))
        cites = [{"filing": DOC, "page": 2}, {"filing": DOC, "fact": FACT}]
        args = {"answer": self.texts.pop(0), "answerable": True, "citations": cites}
        return Step("", [{"name": "final_answer", "args": args}], "m", 100, 10, False, "STOP", 0.1)


def test_a_fact_look_up_that_times_out_in_the_agent_loop_leaves_the_figure_unconfirmed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queries = facts_time_out(monkeypatch)
    llm = Script(f"{TEXT} {EXTRA}", f"{TEXT} {EXTRA}")

    class LoopService(FakeService):
        def run(self, question: str) -> AgentResult:
            check = answers.verifier(self.contexts)  # type: ignore[arg-type]
            return run_agent(llm, question, [], model="m", check=check)  # type: ignore[arg-type]

    service = LoopService(Exception("unused"))
    api.app.dependency_overrides[api.current_service] = lambda: service
    r = TestClient(api.app).post("/ask", json={"question": "Walmart capex?"})
    assert r.status_code == 200
    body = r.json()
    # As if the fact were not found: the loop sent the figure back once, and the response
    # still reports it unconfirmed.
    assert body["verifier"] == {
        "figures": 3,
        "unconfirmed": ["$30,000 million"],
        "too_round": [],
        "sent_back": ["$30,000 million"],
    }
    assert len(llm.sent) == 2 and "$30,000 million" in json.dumps(llm.sent[1][-1])
    assert len(queries) == 2  # the loop's check, then the response's


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (httpx2.ReadTimeout("slow"), 504),
        (httpx2.ConnectError("refused"), 502),
        (RefreshError("login expired"), 502),
    ],
)
def test_the_sdks_own_http_errors_are_mapped(error: Exception, status: int) -> None:
    """google-genai raises httpx2 errors, which are not subclasses of httpx's."""
    c, _ = client(error, offline=False)
    assert c.post("/ask", json={"question": "Walmart capex?"}).status_code == status


def test_ratios_returns_the_table_with_sources_and_the_gap_between_year_ends(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def cell(ticker: str, end: str) -> Cell:
        parts = (Reported("capex", "Capex", 5.0, end, "0000000001-25-000001"),
                 Reported("revenue", "Revenues", 100.0, end, "0000000001-25-000001"))  # fmt: skip
        return Cell(ticker, 2024, 5.0, parts)

    monkeypatch.setattr(
        api.ratios, "table", lambda *a: [cell("NVDA", "2024-01-28"), cell("AMD", "2024-12-28")]
    )
    c, service = client(result())
    body = c.post(
        "/ratios",
        json={"tickers": ["nvda", "AMD"], "ratio": "capex_intensity", "fiscal_years": [2024]},
    ).json()
    assert [(x["company"], x["value"]) for x in body["cells"]] == [
        ("NVIDIA", 5.0),
        ("Advanced Micro Devices", 5.0),
    ]
    assert body["cells"][0]["inputs"][0]["url"].startswith("https://www.sec.gov/Archives/")
    assert (body["unit"], body["year_ends_apart_days"]) == ("percent", 335)
    assert service.asked == []  # no model


def test_ratios_refuses_a_company_outside_the_corpus() -> None:
    c, _ = client(result())
    body = {"tickers": ["TSLA"], "ratio": "net_margin", "fiscal_years": [2024]}
    assert c.post("/ratios", json=body).status_code == 422


def test_replay_refuses_to_start_without_its_cache(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """It used to start healthy on an empty cache and answer every question with a 503."""
    path = tmp_path / "c.sqlite"
    settings = SimpleNamespace(cache_path=path, api_offline=True, api_namespace="answers:x")
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    api.get_service.cache_clear()
    with pytest.raises(FileNotFoundError):
        api.get_service()
    assert not path.exists()
    ResponseCache(path).close()
    with pytest.raises(RuntimeError, match="answers:x"):
        api.get_service()


def test_calculator_inputs_that_are_not_an_object_dont_lose_the_answer():
    trace = [{"tool": "calculator", "args": {"expression": "a + b", "inputs": [1, 2]}}]
    [c] = api.calculations(trace)
    assert c.inputs == {} and c.error
