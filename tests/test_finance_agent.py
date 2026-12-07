"""The Finance Agent Benchmark pieces (D-038): loader, rubric grader, EDGAR-wide tools and
the runner's bookkeeping. Every question and criterion here is made up."""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import duckdb
import pytest

from filing_analyst.datasets import finance_agent as fa
from filing_analyst.datasets.finance_agent import Criterion, Question
from filing_analyst.evals import finance_agent as runner
from filing_analyst.evals import rubric
from filing_analyst.llm import LLM
from filing_analyst.tools import edgar, edgar_wide

RUBRIC = str(
    [
        {"operator": "x", "criteria": "States revenue of $10 million",
         "modifiers": {"severity": 3.0, "category": "must_pass"}},
        {"operator": "x", "criteria": "Names the fiscal year", "modifiers": {"severity": 1.0}},
        {"operator": "x", "criteria": "Gives a reason", "modifiers": {}},
    ]
)  # fmt: skip


def write_csv(path: Path, rows: list[dict[str, str]]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, ["Question", "Question Type", "Expert time (mins)", "Rubric"])
        writer.writeheader()
        writer.writerows(rows)
    return path


def question(**kw: Any) -> dict[str, str]:
    return {"Question": "What was the revenue of Acme (NYSE: ACME)?",
            "Question Type": "Market Analysis", "Expert time (mins)": "5",
            "Rubric": RUBRIC, **kw}  # fmt: skip


def test_load_numbers_questions_in_file_order_and_reads_the_rubric(tmp_path: Path) -> None:
    path = write_csv(tmp_path / "q.csv", [question(), question(**{"Question Type": "Comparables"})])
    qs = fa.load(path)
    assert [q.id for q in qs] == ["fab_01", "fab_02"]
    first = qs[0].criteria
    assert [c.severity for c in first] == [3.0, 1.0, 1.0]  # a missing severity counts 1
    assert [c.must_pass for c in first] == [True, False, False]
    assert qs[1].question_type == "Comparables"


def test_a_missing_file_stops_with_where_to_get_it(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="download"):
        fa.load(tmp_path / "missing.csv")


def test_fingerprint_changes_with_the_rubric() -> None:
    crit = (Criterion("a", 1.0, False),)
    q = Question("fab_01", 1, "t", "q?", crit)
    assert q.fingerprint == Question("fab_01", 1, "t", "q?", crit).fingerprint
    assert (
        q.fingerprint != Question("fab_01", 1, "t", "q?", (Criterion("a", 2.0, False),)).fingerprint
    )


def test_price_questions_are_the_fixed_seven() -> None:
    assert Question("fab_07", 7, "t", "q", ()).needs_price
    assert not Question("fab_01", 1, "t", "q", ()).needs_price
    assert len(fa.PRICE_QUESTIONS) == 7


def test_tickers_are_read_from_exchange_references_in_order() -> None:
    text = "Compare Acme (NYSE: ACME), Beta (Nasdaq:BETA) and Acme again (NYSE : ACME); 10-K."
    assert fa.tickers(text) == ["ACME", "BETA"]
    assert fa.tickers("Brown-Forman (NYSE: BF.B)") == ["BF.B"]
    assert fa.tickers("no tickers in 2024") == []


CRITERIA = (Criterion("a", 3.0, True), Criterion("b", 1.0, False), Criterion("c", 1.0, True))


def reply(*met: bool) -> str:
    return json.dumps({"criteria": [{"number": i, "met": m, "reason": "r"}
                                    for i, m in enumerate(met, 1)]})  # fmt: skip


def test_score_weights_by_severity_and_must_pass_needs_every_one() -> None:
    assert rubric.score(CRITERIA, [True, False, True]) == pytest.approx(80.0)
    assert rubric.all_must_pass(CRITERIA, [True, False, True])
    assert not rubric.all_must_pass(CRITERIA, [True, True, False])
    assert rubric.all_must_pass((Criterion("x", 1.0, False),), [False])  # none to pass


def test_parse_reorders_by_number_and_fails_loudly_on_gaps() -> None:
    text = json.dumps({"criteria": [{"number": 2, "met": False, "reason": "b"},
                                    {"number": 1, "met": True, "reason": "a"}]})  # fmt: skip
    assert rubric.parse(text, 2) == ((True, False), ("a", "b"))
    for bad in [reply(True), reply(True, True, True), "not json",
                json.dumps({"criteria": [{"number": 1, "met": "yes", "reason": ""},
                                         {"number": 2, "met": True, "reason": ""}]})]:  # fmt: skip
        with pytest.raises(RuntimeError):
            rubric.parse(bad, 2)


def test_prompt_numbers_the_criteria() -> None:
    prompt = rubric.build_prompt("q?", CRITERIA, "ans")
    assert "Criteria:\n1. a\n2. b\n3. c\n" in prompt and prompt.endswith("Answer:\nans")


class Grader:
    """A grader cut off mid-JSON at its first budget, that finishes with more."""

    def __init__(self) -> None:
        self.budgets: list[int] = []

    def generate_content(self, *, model: str, contents: str, config: Any) -> Any:
        self.budgets.append(config.max_output_tokens)
        cut = config.max_output_tokens <= rubric.MAX_TOKENS
        text = '{"criteria": [{"num' if cut else reply(True, False, True)
        usage = SimpleNamespace(prompt_token_count=9, candidates_token_count=9,
                                thoughts_token_count=0)  # fmt: skip
        cand = SimpleNamespace(finish_reason=SimpleNamespace(name="MAX_TOKENS" if cut else "STOP"))
        return SimpleNamespace(text=text, usage_metadata=usage, candidates=[cand])


def test_a_cut_off_grade_is_asked_again_and_replays_offline(tmp_path: Path) -> None:
    from filing_analyst.cache import ResponseCache

    models = Grader()
    cache = ResponseCache(tmp_path / "c.sqlite")
    llm = LLM(client=SimpleNamespace(models=models), cache=cache, namespace="g")
    assert rubric.grade(llm, "q", CRITERIA, "a", model="j").met == (True, False, True)
    assert models.budgets == [rubric.MAX_TOKENS, rubric.RETRY_MAX_TOKENS]
    offline = LLM(client=SimpleNamespace(models=models), cache=cache, namespace="g", offline=True)
    assert rubric.grade(offline, "q", CRITERIA, "a", model="j").met == (True, False, True)
    assert len(models.budgets) == 2


def filing(filed: date, accession: str, form: str = "10-K") -> edgar.Filing:
    return edgar.Filing("0000000001", form, filed, None, accession, "main.htm", ())


@pytest.fixture
def listed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(edgar_wide, "company", lambda t: edgar.CompanyId(t, "0000000001", "Acme"))
    monkeypatch.setattr(edgar, "filings", lambda cik: [
        filing(date(2025, 2, 1), "a-1"), filing(date(2026, 3, 31), "a-2", "8-K"),
        filing(date(2026, 4, 1), "a-3"),
    ])  # fmt: skip
    monkeypatch.setattr(edgar, "filing_documents", lambda cik, acc: [
        ("main.htm", "10-K"), ("ex99.htm", "EX-99.1"), ("index.htm", ""), ("r.xml", "XML"),
    ])  # fmt: skip


@pytest.mark.usefixtures("listed")
def test_list_filings_stops_at_the_date_and_lists_documents() -> None:
    tools = edgar_wide.EdgarTools(date(2026, 3, 31), llm=None)  # type: ignore[arg-type]
    out = tools.list_filings("acme", end="2027-01-01")
    assert [f["accession"] for f in out["filings"]] == ["a-2", "a-1"]  # newest first
    assert out["filings"][0]["documents"] == [
        {"name": "main.htm", "type": "10-K"}, {"name": "ex99.htm", "type": "EX-99.1"},
    ]  # fmt: skip
    assert [f["accession"] for f in tools.list_filings("acme", forms=["10-k"])["filings"]] == [
        "a-1"
    ]


@pytest.mark.usefixtures("listed")
def test_search_filing_refuses_a_filing_after_the_date() -> None:
    tools = edgar_wide.EdgarTools(date(2026, 3, 31), llm=None)  # type: ignore[arg-type]
    with pytest.raises(LookupError, match="list_filings"):
        tools.search_filing("ACME", "a-3", "revenue")


@pytest.mark.usefixtures("listed")
def test_searched_documents_are_the_main_one_and_its_exhibits() -> None:
    f = filing(date(2025, 2, 1), "a-1")
    assert edgar_wide.searched_documents("1", f, None) == ["main.htm", "ex99.htm"]
    assert edgar_wide.searched_documents("1", f, "ex99.htm") == ["ex99.htm"]
    with pytest.raises(LookupError, match=r"main\.htm"):
        edgar_wide.searched_documents("1", f, "other.htm")


def test_delisted_companies_resolve_from_the_fixed_table() -> None:
    assert edgar_wide.company(" sgen ").cik == "0001060736"


def test_load_facts_drops_facts_filed_after_the_date(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = tmp_path / "facts.duckdb"
    seen: list[list[str]] = []

    def fake_load(tickers: list[str], path: Path, resolve: Any) -> int:
        seen.append(tickers)
        con = duckdb.connect(str(path))
        con.execute("CREATE TABLE facts (ticker VARCHAR, filed DATE)")
        con.execute("INSERT INTO facts VALUES ('A', '2026-03-31'), ('A', '2026-04-01')")
        con.close()
        return 2

    monkeypatch.setattr(runner.facts, "load", fake_load)
    qs = [Question("fab_01", 1, "t", "Acme (NYSE: A) and Beta (NASDAQ: B)", ()),
          Question("fab_02", 2, "t", "Acme (NYSE: A)", ())]  # fmt: skip
    assert runner.load_facts(qs, store, date(2026, 3, 31)) == 1
    assert seen == [["A", "B"]]


def row(i: int, score: float, passed: bool, price: bool = False, **kw: Any) -> dict[str, Any]:
    return {"id": f"fab_{i:02d}", "question_type": "T", "needs_price": price, "score": score,
            "all_must_pass": passed, "figures": 2, "figures_confirmed": 1, "seconds": 10.0,
            "gen_input_tokens": 0, "gen_output_tokens": 0, "grader_input_tokens": 0,
            "grader_output_tokens": 0, "question": "q", "reasons": ["r"], "trace": [],
            **kw}  # fmt: skip


def test_summary_groups_and_counts_errors() -> None:
    rows = [row(1, 100.0, True, stopped="step_limit"),
            row(2, 50.0, False, price=True, stopped="answered"),
            {"id": "fab_03", "question_type": "T", "needs_price": False, "error": "x"}]  # fmt: skip
    out = runner.summarize(rows, "m", "j")
    assert out["overall"]["questions"] == 3 and out["overall"]["graded"] == 2
    assert out["overall"]["score"]["mean"] == 75.0
    assert out["no_price"]["score"]["mean"] == 100.0 and out["price"]["graded"] == 1
    assert out["errors"] == 1 and out["faithfulness"]["share"] == 0.5
    assert out["stopped"] == {"answered": 1, "step_limit": 1}


def test_committed_rows_hold_no_question_or_rubric_text() -> None:
    kept = runner.public(row(1, 100.0, True))
    assert not {"question", "reasons", "trace"} & set(kept) and kept["score"] == 100.0


def test_committed_answers_drop_runs_copied_from_the_question() -> None:
    q = "Using the midpoint of the company's guidance for fiscal 2027, what is implied revenue?"
    a = "Taking the midpoint of the company's guidance for fiscal 2027, revenue is $10."
    assert runner.without_question(a, q) == "Tak[question text]revenue is $10."
    assert runner.without_question("Revenue is $10.", q) == "Revenue is $10."
    kept = runner.public(row(1, 100.0, True, question=q, answer=a))
    assert "guidance for fiscal 2027" not in kept["answer"]


def test_the_frozen_run_is_the_final_agent() -> None:
    run = runner.frozen_run()
    assert (run["step_limit"], run["judge_model"]) == (6, "gemini-3.1-pro-preview")


def test_a_cited_name_that_names_no_filing_confirms_nothing(monkeypatch, tmp_path):
    def missing(doc_name: str) -> list[str]:
        raise LookupError(doc_name)

    monkeypatch.setattr(edgar_wide, "pages_of", missing)
    page, _ = runner.edgar_sources(tmp_path / "facts.duckdb")
    assert page("XYZ_10-K_0000000000-25-000001", 0) == ""


def test_a_failed_download_fails_the_question_and_is_not_cached(monkeypatch, tmp_path):
    calls = []

    def flaky(doc_name: str) -> list[str]:
        calls.append(doc_name)
        if len(calls) == 1:
            raise OSError("connection reset")
        return ["page zero", "page one"]

    monkeypatch.setattr(edgar_wide, "pages_of", flaky)
    page, _ = runner.edgar_sources(tmp_path / "facts.duckdb")
    with pytest.raises(OSError):
        page("ABC_10-K_0000000000-25-000001", 1)
    assert page("ABC_10-K_0000000000-25-000001", 1) == "page one"
