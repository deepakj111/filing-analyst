"""The negative control for the faithfulness check (D-046). No data, no model."""

from __future__ import annotations

import random
from typing import Any

from filing_analyst.evals import chance_control as cc

PAGES = {("WMT_10K", 0): "Capital expenditures (26,642). Item 5.", ("KO_10K", 0): "Item 7."}


def page(doc: str, number: int) -> str:
    return PAGES.get((doc, number), "")


def row(qid: str, answer: str, doc: str) -> dict[str, Any]:
    return {"id": qid, "answer": answer, "cited_pages": [[doc, 0]], "label": "correct"}


def test_the_partner_shares_the_fewest_companies() -> None:
    names = {"a": {"WMT"}, "b": {"WMT", "KO"}, "c": {"KO"}}
    rows = [row("a", "", "WMT_10K"), row("b", "", "WMT_10K"), row("c", "", "KO_10K")]
    partner = cc.partner(rows[0], rows, names, random.Random(0))  # noqa: S311
    assert partner is not None and partner["id"] == "c"


def test_a_round_figure_confirms_by_chance_and_a_precise_one_does_not() -> None:
    names = {"w": {"WMT"}, "k": {"KO"}}
    rows = [
        row("w", "Capex was $26,642 million.", "WMT_10K"),
        row("k", "Leases total $5 billion and debt $41,123 million.", "KO_10K"),
    ]
    r = cc.control_run(rows, names, page, lambda filing, text: [])
    assert r["own"]["checkable"] == [1, 2] and r["own"]["round"] == [0, 1]
    # Coca-Cola's answer checked against Walmart's page: "Item 5" confirms "$5 billion".
    assert r["other"]["round"] == [1, 1] and r["other"]["checkable"] == [0, 2]
    assert r["partners_sharing_a_company"] == 0
