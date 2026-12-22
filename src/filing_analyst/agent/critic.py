"""The critic (D-036): one call reads the question, what the tools returned and the
answer, and either accepts the answer or gives a revised one.

A revision cites its sources as `final_answer` does. With the verifier on, the revision is
checked like any final answer: figures that nothing it cites holds go back to the critic
once, to correct, cite or drop (2026-12-06).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from filing_analyst.agent.loop import AgentResult, log_turn, parse_final
from filing_analyst.agent.toolset import FINAL_ANSWER
from filing_analyst.generate.answer import Answer
from filing_analyst.llm import LLM, Step

MAX_EVIDENCE_CHARS = 300_000

SYSTEM = (
    "You review another analyst's answer to a question about public companies' SEC filings. "
    "You are given the question, every tool call they made with what it returned, and their "
    "answer. Check that each company and fiscal period asked about is covered, that each "
    "figure matches the tool results and is the line the question means, that the "
    "arithmetic and the comparison are right, and that the conclusion follows. Reply ok "
    "unless you find an error that the tool results show. Do not rewrite for style, and do "
    "not use knowledge that is not in the tool results. When revising, give the complete "
    "answer, with its figures, and cite the source of each figure you add or change: the "
    "filing and page, or the filing and XBRL concept, as the tool results name them."
)
REVIEW = {
    "name": "review",
    "description": "Accept the answer, or replace it.",
    "parameters": {
        "type": "object",
        "properties": {
            "verdict": {"type": "string", "enum": ["ok", "revise"]},
            "problem": {"type": "string", "description": "What is wrong, when revising."},
            "answer": {"type": "string", "description": "The complete revised answer."},
            "answerable": {"type": "boolean"},
            "citations": FINAL_ANSWER["parameters"]["properties"]["citations"],  # type: ignore[index]
        },
        "required": ["verdict"],
    },
}

# Sent once, when the verifier finds figures of the revision in no source it cites.
CHECK_NOTE = (
    "A program looked for each figure of your revised answer in the pages and XBRL facts "
    "the answer cites and did not find these: {figures}. Call review again with verdict "
    "revise and the complete answer. For each of them: correct it if it is wrong; cite the "
    "page, or the filing and XBRL concept, that holds it; or drop it if no tool result "
    "holds it. A figure computed from cited inputs may stay if the answer shows them."
)


def evidence(results: list[str], limit: int = MAX_EVIDENCE_CHARS) -> str:
    """The tool results, each cut to an equal share when together they are too long."""
    if sum(map(len, results)) > limit:
        share = limit // len(results)
        results = [r if len(r) <= share else r[:share] + " [cut]" for r in results]
    return "\n\n".join(results)


def _revision(turn: Step, before: Answer) -> Answer | None:
    """The answer a `review` turn gives, or None when it keeps the one before. A revision
    with no number has dropped the answer (as with the verifier), and a cut-off reply is
    not trusted."""
    args = turn.calls[0]["args"] if turn.calls else {}
    text = str(args.get("answer") or "")
    if (
        args.get("verdict") != "revise"
        or not any(c.isdigit() for c in text)
        or turn.finish_reason not in ("", "STOP")
    ):
        return None
    new = parse_final(
        {"answer": text, "answerable": args.get("answerable", True),
         "citations": args.get("citations") or []}
    )  # fmt: skip
    # The figures the revision keeps are still cited where the first answer cited them.
    new.cited_pages = list(dict.fromkeys(before.cited_pages + new.cited_pages))
    new.cited_facts = list(dict.fromkeys(before.cited_facts + new.cited_facts))
    new.citations = before.citations
    new.parse_failed = False
    return new


def criticise(
    llm: LLM,
    question: str,
    result: AgentResult,
    *,
    model: str,
    thinking_budget: int | None = None,
    check: Callable[[Answer], list[str]] | None = None,
) -> AgentResult:
    """`result` with the critic's calls counted, and its revision in place when it gave one
    that states a figure. With `check` (the verifier), the revision is checked."""
    answer = result.answer
    text = (
        f"Question:\n{question}\n\nTool calls and results:\n{evidence(result.results)}"
        f"\n\nAnswer under review:\n{answer.text}"
    )
    messages: list[dict[str, Any]] = [{"role": "user", "text": text}]

    def call() -> Step:
        turn = llm.chat(
            messages, model=model, system=SYSTEM, tools=[REVIEW], only_tool="review",
            thinking_budget=thinking_budget, max_output_tokens=8192,
        )  # fmt: skip
        log_turn("critic", turn)
        return turn

    turns = [call()]
    args = turns[0].calls[0]["args"] if turns[0].calls else {}
    revised = _revision(turns[0], answer)
    problems: list[str] | None = None
    second = False
    if revised is not None and check is not None:
        problems = check(revised)
        if problems:
            note = CHECK_NOTE.format(figures="; ".join(problems))
            messages.append({"role": "model", "text": turns[0].text, "calls": turns[0].calls})
            messages.append(
                {"role": "tool", "results": [{"name": "review", "response": {"error": note}}]}
            )
            turns.append(call())
            again = _revision(turns[1], revised)
            if again is not None:
                revised, second = again, True

    if revised is not None:
        answer.text = revised.text
        answer.answerable = revised.answerable
        answer.cited_pages = revised.cited_pages
        answer.cited_facts = revised.cited_facts
        answer.finish_reason = turns[-1].finish_reason if second else turns[0].finish_reason
    used_in = sum(t.input_tokens for t in turns)
    used_out = sum(t.output_tokens for t in turns)
    used_s = sum(t.latency_s or 0.0 for t in turns)
    answer.input_tokens += used_in
    answer.output_tokens += used_out
    answer.latency_s = round((answer.latency_s or 0.0) + used_s, 3)
    result.trace.append(
        {"critic": args.get("verdict"), "problem": str(args.get("problem") or ""),
         "revised": revised is not None, "check": problems, "revised_again": second,
         "input_tokens": used_in, "output_tokens": used_out, "latency_s": round(used_s, 3)}
    )  # fmt: skip
    return result
