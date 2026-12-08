"""Which figures an answer states, and what confirms one (D-036). No network."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from filing_analyst.evals import faithfulness as f


def values(text: str) -> list[float]:
    return [x.value for x in f.figures(text)]


def test_money_and_large_counts_are_figures_and_nothing_else_is() -> None:
    text = "In fiscal 2025 (page 48, 8 companies), margin was 12.4% on $1,069 million."
    assert values(text) == [1_069_000_000]
    assert values("Revenue was $2.5 billion; headcount 12,000.") == [2.5e9, 12_000]
    assert values(r"\frac{\$439,538\text{ thousand}}{\$7,361{,}364\text{ thousand}}") == [
        439_538_000,
        7_361_364_000,
    ]
    assert values("$636 million, again $636 million") == [636_000_000]  # counted once


def test_a_figure_is_confirmed_at_the_precision_it_is_written_with() -> None:
    [rounded] = f.figures("$2.5 billion")
    assert f.confirmed(rounded, [], [2_544_000_000])
    assert not f.confirmed(rounded, [], [2_560_000_000])
    [exact] = f.figures("$9,447 million")
    assert f.confirmed(exact, [9447.0], [])  # a page's table, in millions
    assert f.confirmed(exact, [], [-9_447_000_000])  # signs are ignored
    assert not f.confirmed(exact, [9448.0], [9_448_000_000])
    [bare] = f.figures("$9,447")  # under an "in millions" heading
    assert f.confirmed(bare, [], [9_447_000_000])
    assert not f.confirmed(exact, [], [9_447])  # a scale word fixes the unit


def test_only_cited_sources_confirm_and_the_citations_own_numbers_do_not() -> None:
    row: dict[str, Any] = {
        "answer": "Capex was $1,069 million and cash flow $28,090 million; tax $5 million.",
        "cited_pages": [["A_10K", 3]],
        "cited_facts": [["B_10K", "Revenues: 5,000,000"]],
    }
    pages = {("A_10K", 3): "Purchases (1,069)"}
    got = f.score_row(row, lambda d, p: pages[(d, p)], lambda filing, text: [28_090e6])
    assert got == (2, 3)


def test_a_financebench_page_is_read_when_the_filing_is_not_in_the_analyst_corpus(
    monkeypatch: Any, tmp_path: Any
) -> None:
    pdf = tmp_path / "3M_2018_10K.pdf"
    pdf.write_bytes(b"")
    monkeypatch.setattr(f.analyst_corpus, "documents", lambda: [])
    monkeypatch.setattr(f.financebench, "pdf_path", lambda name: tmp_path / f"{name}.pdf")
    monkeypatch.setattr(
        f, "load_or_parse", lambda path, out: [SimpleNamespace(text=t) for t in ("p1", "p2")]
    )
    f._pages.cache_clear()
    try:
        assert f.page_text("3M_2018_10K", 1) == "p2"
        assert f.page_text("3M_2018_10K", 2) == ""  # past the end
        assert f.page_text("NOT_A_FILING", 0) == ""
    finally:
        f._pages.cache_clear()


def test_cut_off_and_failed_answers_are_left_out() -> None:
    rows = [
        {"id": "a", "answer": "none", "cited_pages": []},
        {"id": "b", "answer": "$5 million", "parse_failed": True},
        {"id": "c", "label": "error"},
    ]
    report = f.score_run(rows)
    assert (report["answers"], report["cut_off_left_out"], report["share"]) == (1, 1, None)


def test_only_the_verifier_reads_a_timed_out_fact_look_up_as_not_found(monkeypatch: Any) -> None:
    """D-041: the verifier goes on without the fact; the metric still raises, so a slow
    query cannot lower a score, and any other failure still raises in both."""
    fact = ("WMT_FY2026_10K", "Revenues 0000104169-26-000055")

    def timed_out(query: str, path: Any = None) -> dict[str, Any]:
        raise TimeoutError("query stopped after 10 s")

    monkeypatch.setattr(f.facts, "sql", timed_out)
    assert f.verifier_fact_values(*fact) == []
    with pytest.raises(TimeoutError):
        f.fact_values(*fact)
    row = {"answer": "Revenue was $5 million.", "cited_pages": [], "cited_facts": [fact]}
    with pytest.raises(TimeoutError):
        f.score_row(row, page=lambda d, p: "")

    def failed(query: str, path: Any = None) -> dict[str, Any]:
        raise ValueError("query failed: no such table")

    monkeypatch.setattr(f.facts, "sql", failed)
    with pytest.raises(ValueError):
        f.verifier_fact_values(*fact)


def test_significant_digits_decide_whether_a_figure_is_checkable() -> None:
    """D-046: a figure to fewer than 3 significant digits matches by chance too often."""
    digits = {x.text: (x.digits, x.checkable) for x in f.figures(
        "$5 billion, $5.0 billion, $11 million, $2.78 billion, $210 million, $0.05 billion, "
        "$26,642 million"
    )}  # fmt: skip
    assert digits == {
        "$5 billion": (1, False), "$5.0 billion": (2, False), "$11 million": (2, False),
        "$2.78 billion": (3, True), "$210 million": (3, True), "$0.05 billion": (1, False),
        "$26,642 million": (5, True),
    }  # fmt: skip


def test_the_run_score_keeps_its_share_and_adds_the_checkable_one() -> None:
    rows = [{"id": "a", "answer": "Capex $1,069 million; leases $5 billion; debt $2,428 million.",
             "cited_pages": [["A_10K", 3]]}]  # fmt: skip
    page = {("A_10K", 3): "Purchases (1,069). Item 5."}
    split = f.score_row_checkable(rows[0], lambda d, p: page[(d, p)], lambda a, b: [])
    assert split == (1, 2, 1, 1)  # "$5 billion" confirmed by "Item 5"
    report = f.score_run([{"id": "b", "answer": "Leases $5 billion; debt $2,428 million."}])
    assert (report["figures"], report["confirmed"], report["share"]) == (2, 0, 0.0)
    assert (report["checkable_figures"], report["round_figures"]) == (1, 1)
    assert report["per_question"] == {"b": [0, 2]}
