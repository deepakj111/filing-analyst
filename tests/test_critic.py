"""The critic (D-036): when its revision replaces the answer, and what it counts."""

from __future__ import annotations

from typing import Any

from filing_analyst.agent.critic import criticise, evidence
from filing_analyst.agent.loop import AgentResult
from filing_analyst.generate.answer import Answer
from filing_analyst.llm import Step


class Model:
    def __init__(self, args: dict[str, Any]) -> None:
        self.args = args
        self.read = ""

    def chat(self, messages: list[dict[str, Any]], **kw: Any) -> Step:
        self.read = messages[0]["text"]
        return Step("", [{"name": "review", "args": self.args}], "m", 50, 5, False, "STOP", 2.0)


def review(args: dict[str, Any]) -> tuple[AgentResult, Model]:
    answer = Answer("Acme: $1.", True, [], input_tokens=100, latency_s=1.0)
    model = Model(args)
    result = AgentResult(answer, [], results=["xbrl_facts({}) -> 2"])
    return criticise(model, "Q?", result, model="m"), model  # type: ignore[arg-type]


def test_a_revision_replaces_the_answer_and_is_counted() -> None:
    r, model = review({"verdict": "revise", "answer": "Acme: $2."})
    assert r.answer.text == "Acme: $2." and r.trace[-1]["revised"]
    assert r.answer.input_tokens == 150 and r.answer.latency_s == 3.0
    assert "xbrl_facts({}) -> 2" in model.read and "Acme: $1." in model.read


def test_ok_or_a_revision_without_a_number_keeps_the_answer() -> None:
    for args in ({"verdict": "ok", "answer": "Acme: $3."},
                 {"verdict": "revise", "answer": "Let me check."}):  # fmt: skip
        r, _ = review(args)
        assert r.answer.text == "Acme: $1." and not r.trace[-1]["revised"]


def test_long_results_are_cut_to_equal_shares() -> None:
    assert evidence(["a" * 50, "b" * 5], limit=20) == "a" * 10 + " [cut]\n\nbbbbb"


class Script:
    """Replies with each of `replies` in turn, and keeps what it was sent."""

    def __init__(self, *replies: dict[str, Any]) -> None:
        self.replies, self.sent = list(replies), []

    def chat(self, messages: list[dict[str, Any]], **kw: Any) -> Step:
        self.sent.append(list(messages))
        args = self.replies.pop(0)
        return Step("", [{"name": "review", "args": args}], "m", 50, 5, False, "STOP", 2.0)


def checked(model: Script, check: Any) -> AgentResult:
    answer = Answer("Acme: $1.", True, [], cited_pages=[("A_10K", 3)], latency_s=1.0)
    result = AgentResult(answer, [], results=["xbrl_facts({}) -> 2"])
    return criticise(model, "Q?", result, model="m", check=check)  # type: ignore[arg-type]


def test_a_revision_adds_its_citations_and_a_confirmed_one_is_not_sent_back() -> None:
    cite = {"filing": "B_10K", "fact": "Revenues FY2025 0000000000-25-000001"}
    model = Script({"verdict": "revise", "answer": "Acme: $2.", "citations": [cite]})
    r = checked(model, lambda a: [])
    assert r.answer.text == "Acme: $2." and len(model.sent) == 1
    assert r.answer.cited_pages == [("A_10K", 3)]
    assert r.answer.cited_facts == [("B_10K", cite["fact"])]
    assert r.trace[-1]["check"] == [] and not r.trace[-1]["revised_again"]


def test_unconfirmed_figures_go_back_once_and_the_second_revision_counts() -> None:
    model = Script(
        {"verdict": "revise", "answer": "Acme: $2 and $7."},
        {"verdict": "revise", "answer": "Acme: $2."},
    )
    r = checked(model, lambda a: ["$7"] if "$7" in a.text else [])
    assert r.answer.text == "Acme: $2." and r.trace[-1]["revised_again"]
    assert "$7" in str(model.sent[1][-1]) and r.answer.input_tokens == 100
    assert r.answer.latency_s == 5.0


def test_a_second_reply_without_a_number_keeps_the_first_revision() -> None:
    model = Script(
        {"verdict": "revise", "answer": "Acme: $2 and $7."},
        {"verdict": "revise", "answer": "I need to look again."},
    )
    r = checked(model, lambda a: ["$7"])
    assert r.answer.text == "Acme: $2 and $7." and not r.trace[-1]["revised_again"]


def test_an_accepted_answer_is_not_checked_again() -> None:
    calls: list[str] = []
    r = checked(Script({"verdict": "ok"}), lambda a: calls.append(a.text) or ["$1"])
    assert r.answer.text == "Acme: $1." and calls == []
