"""The Streamlit pages, run headless against a stubbed API."""

from __future__ import annotations

from typing import Any

import pytest

pytest.importorskip("streamlit")  # the optional `ui` extra
import httpx
import streamlit as st
from streamlit.testing.v1 import AppTest

from filing_analyst.agent.orchestrator import MAX_COMPANIES

PAGE = "../src/filing_analyst/ui.py"
# AppTest allows 3 s per run by default; a cold first run with streamlit imports can take longer.
QUESTION = "What was Walmart's capital expenditures for fiscal 2026?"
PEER = (
    "Comparing each company's fiscal 2024, which of Walmart, Target and Costco had the lowest "
    "net margin?"
)
PEER_BODY = {"tickers": ["WMT", "TGT", "COST"], "ratio": "net_margin", "fiscal_year": 2024,
             "highest": False}  # fmt: skip
GETS: dict[str, Any] = {
    "/health": {"status": "ok", "replay": True, "namespace": "n", "companies": 33, "filings": 144},
    "/companies": [{"ticker": t, "name": n, "sector": "s", "peer_group": "retail"}
                   for t, n in [("WMT", "Walmart"), ("TGT", "Target"), ("COST", "Costco")]],
    "/metrics": [{"key": "net_margin", "label": "net margin", "unit": "percent"},
                 {"key": "gross_margin", "label": "gross margin", "unit": "percent"}],
    "/examples": [
        {"id": "a", "type": "single", "question": QUESTION, "endpoint": "/ask",
         "request": {"question": QUESTION}},
        {"id": "b", "type": "peer", "question": PEER, "endpoint": "/compare",
         "request": PEER_BODY},
    ],
}  # fmt: skip
ANSWER: dict[str, Any] = {
    "question": QUESTION, "status": "answered",
    "answer": "Walmart's fiscal 2026 capital expenditures were $26,617 million.",
    "answerable": True, "parse_failed": False, "companies": ["Walmart"],
    "citations": [{"filing": "WMT_FY2026_10K", "company": "Walmart", "page": 56,
                   "url": "https://www.sec.gov/x-index.htm", "text": "Payments (26,617)"}],
    "facts": [
        {"filing": "WMT_FY2026_10K", "fact": "PaymentsToAcquirePropertyPlantAndEquipment",
         "reported": [{"concept": "PaymentsToAcquirePropertyPlantAndEquipment", "value": 26617e6,
                       "unit": "USD", "fiscal_year": 2026, "period_end": "2026-01-31",
                       "url": "https://www.sec.gov/x-index.htm"}]},
        {"filing": "WMT_FY2026_10K", "fact": "Capital expenditures table", "reported": []},
    ],
    "calculations": [{"expression": "a - b", "inputs": {"a": 2.0, "b": 1.0}, "result": 1.0,
                      "steps": ["2 - 1 = 1"], "error": None, "worker": None}],
    "verifier": {"figures": 1, "unconfirmed": [], "too_round": [], "sent_back": []},
    "critic": {"verdict": "ok", "revised": False, "problem": ""},
    "steps": 4, "tool_calls": 3, "stopped": "answered",
    "usage": {"input_tokens": 19729, "output_tokens": 1591, "cost_usd": 0.0439,
              "model_seconds": 48.8},
    "model": "gemini-3.8-flash", "replay": True, "trace": [{"step": 1, "tool": "xbrl_facts"}],
}  # fmt: skip


RATIOS: dict[str, Any] = {
    "ratio": "net margin", "unit": "percent", "year_ends_apart_days": 335,
    "cells": [{"ticker": "WMT", "company": "Walmart", "fiscal_year": 2024, "value": 2.39,
               "missing": "", "inputs": [{"metric": "net_income", "concept": "NetIncomeLoss",
               "value": 15511e6, "period_end": "2024-01-31", "accession": "a",
               "url": "https://www.sec.gov/x-index.htm"}]},
              {"ticker": "JPM", "company": "JPMorgan", "fiscal_year": 2024, "value": None,
               "missing": "no revenue tagged", "inputs": []}],
}  # fmt: skip


def click(at: AppTest, label: str) -> None:
    next(b for b in at.button if b.label == label).click().run()


@pytest.fixture(autouse=True)
def _fresh_cache() -> None:
    st.cache_data.clear()


def stub(
    monkeypatch: pytest.MonkeyPatch, status: int = 200, body: dict[str, Any] | None = None,
    up: bool = True,
) -> list[tuple[str, dict[str, Any]]]:  # fmt: skip
    sent: list[tuple[str, dict[str, Any]]] = []

    def get(url: str, **kw: Any) -> httpx.Response:
        if not up:
            raise httpx.ConnectError("refused")
        return httpx.Response(
            200, json=GETS[url.split("8000")[-1]], request=httpx.Request("GET", url)
        )

    def post(url: str, json: dict[str, Any], **kw: Any) -> httpx.Response:
        if url.endswith("/ratios"):
            return httpx.Response(200, json=RATIOS, request=httpx.Request("POST", url))
        sent.append((url.split("8000")[-1], json))
        return httpx.Response(status, json=body or ANSWER, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "get", get)
    monkeypatch.setattr(httpx, "post", post)
    return sent


def test_ask_shows_the_answer_its_sources_and_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    sent = stub(monkeypatch)
    at = AppTest.from_file(PAGE, default_timeout=30).run()
    assert "33 companies · 144 filings" in at.sidebar.success[0].value
    assert at.sidebar.info  # replay mode is shown
    at.selectbox(key="ask_example").select(QUESTION).run()
    assert at.text_area(key="ask_question").value == QUESTION
    click(at, "Ask")
    assert sent == [("/ask", {"question": QUESTION})]
    # The amount's "$" is escaped, so Streamlit does not read it as the start of a formula.
    assert any(m.value == ANSWER["answer"].replace("$", r"\$") for m in at.markdown)
    labels = [e.label for e in at.expander]
    assert "Walmart · WMT FY2026 10K · page 56" in labels and "Trace" in labels
    assert any("1 of 1 figures found" in i.value for i in at.info)
    assert not at.error and not at.warning
    assert list(at.dataframe[0].value["value"]) == ["$26,617.0M"]
    assert any("Capital expenditures table" in c.value for c in at.caption)  # names no fact


def test_replay_does_not_offer_a_question_it_cannot_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    sent = stub(monkeypatch)
    at = AppTest.from_file(PAGE, default_timeout=30).run()
    at.text_area(key="ask_question").input("What will Walmart earn next year?").run()
    assert next(b for b in at.button if b.label == "Ask").disabled
    # A selection the evaluation never asked still gets its table, without the agent's button.
    at.multiselect(key="compare_tickers").set_value(["WMT", "TGT"]).run()
    assert len(at.dataframe) == 1
    assert "Ask the agent for a cited answer" not in [b.label for b in at.button]
    assert not sent


def test_compare_fills_its_form_from_an_evaluated_example(monkeypatch: pytest.MonkeyPatch) -> None:
    sent = stub(monkeypatch, body={**ANSWER, "question": PEER, "companies": ["Walmart", "Target"]})
    at = AppTest.from_file(PAGE, default_timeout=30).run()
    at.selectbox(key="compare_example").select(PEER).run()
    assert at.multiselect(key="compare_tickers").value == ["WMT", "TGT", "COST"]
    assert at.radio(key="compare_which").value == "lowest"
    assert not sent  # the table needs no agent
    assert any("11 months apart" in w.value for w in at.warning)
    assert list(at.dataframe[0].value["ratio"]) == ["2.4%", "no revenue tagged"]
    click(at, "Ask the agent for a cited answer")
    assert sent == [("/compare", PEER_BODY)]


def test_no_answer_and_api_errors_are_shown(monkeypatch: pytest.MonkeyPatch) -> None:
    stub(monkeypatch, body={**ANSWER, "status": "no_answer", "answer": "No answer: limits."})
    at = AppTest.from_file(PAGE, default_timeout=30).run()
    at.text_area(key="ask_question").input(QUESTION).run()
    click(at, "Ask")
    assert [e.value for e in at.error] == ["No answer: limits."]

    stub(monkeypatch, 503, {"detail": "replay mode: not cached"})
    click(at, "Ask")
    assert [e.value for e in at.error] == ["replay mode: not cached"]


def test_both_company_pickers_stop_at_the_api_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    stub(monkeypatch)
    at = AppTest.from_file(PAGE, default_timeout=30).run()
    for key in ("compare_tickers", "screen_tickers"):
        assert at.multiselect(key=key).proto.max_selections == MAX_COMPANIES


def test_a_plain_text_error_is_shown_not_raised(monkeypatch: pytest.MonkeyPatch) -> None:
    stub(monkeypatch)
    at = AppTest.from_file(PAGE, default_timeout=30).run()

    def post(url: str, json: dict[str, Any], **kw: Any) -> httpx.Response:
        return httpx.Response(500, text="Internal Server Error", request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    at.text_area(key="ask_question").input(QUESTION).run()
    click(at, "Ask")
    assert not at.exception
    assert [e.value for e in at.error] == ["HTTP 500: Internal Server Error"]


def test_an_unreachable_api_disables_the_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    stub(monkeypatch, up=False)
    at = AppTest.from_file(PAGE, default_timeout=30).run()
    assert "API not reachable" in at.sidebar.error[0].value
    assert all(b.disabled for b in at.button)
