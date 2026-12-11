"""LLM judge: correct, incorrect or declined, for every answer set (FinanceBench, EDGAR,
the analyst set).

The labels follow the FinanceBench paper's grading. The judge sees the
question, the gold answer, the gold justification and the candidate answer,
and must apply the rubric below. Its agreement with human labels is
measured separately (judge validation), so its scores are trusted only as
far as that agreement shows.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Literal

from filing_analyst.llm import LLM, CacheMissError, Completion

Label = Literal["correct", "incorrect", "declined"]
JUDGE_VERSION = "judge-v2"  # v2: precision rule for ratios and percentages

SYSTEM = """You grade answers to financial questions about company filings against a gold answer.

Labels:
- "correct": the candidate states the gold answer's key fact, number or conclusion.
  - Ratios, percentages and other numbers given to a stated precision (for example
    "65.4%", "0.66", or a question that says "round to one decimal place") must agree
    within one unit of the last decimal: 65.4 accepts 65.3 to 65.5; 0.66 accepts 0.65
    to 0.67. A value outside that range is incorrect even if it is close.
  - Monetary amounts may differ by rounding up to 1% relative difference. Equivalent
    forms count ("$1,577 million" = "$1.577 billion").
  - Extra detail is fine unless it contradicts the gold answer.
  - For yes/no or judgment questions, the conclusion must match the gold answer's, with
    reasoning that does not contradict it.
- "incorrect": a wrong number, wrong period, wrong scale (thousands vs millions), wrong
  conclusion, or an answer that contradicts the gold answer. A partially correct answer
  that misses the main point is incorrect.
- "declined": the candidate does not give an answer, for example it says the information
  is not available, or it only describes what would be needed.

Grade the answer, not the reasoning style. Use the gold justification only to understand
how the gold answer was derived."""

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "label": {"type": "string", "enum": ["correct", "incorrect", "declined"]},
        "reason": {"type": "string"},
    },
    "required": ["label", "reason"],
}


@dataclass(frozen=True)
class Verdict:
    label: Label
    reason: str
    input_tokens: int
    output_tokens: int


JUDGE_MAX_TOKENS = 1024
RETRY_MAX_TOKENS = 8192


def build_prompt(question: str, gold: str, justification: str, candidate: str) -> str:
    return (
        f"Question:\n{question}\n\n"
        f"Gold answer:\n{gold}\n\n"
        f"Gold justification:\n{justification or '(none)'}\n\n"
        f"Candidate answer:\n{candidate}"
    )


def judge(
    llm: LLM, question: str, gold: str, justification: str, candidate: str, *, model: str
) -> Verdict:
    def ask(max_output_tokens: int) -> Completion:
        return llm.generate(
            build_prompt(question, gold, justification, candidate),
            model=model,
            system=SYSTEM,
            temperature=0.0,
            max_output_tokens=max_output_tokens,
            json_schema=SCHEMA,
        )

    # A thinking judge spends part of its output budget thinking, and on a hard case
    # its reply can be cut off mid-JSON (5 unanswerable test questions, D-037). Such a
    # reply is never cached, so it is asked once more with room to finish. A reply that
    # finished the first time keeps its cache key, so no earlier verdict changes.
    try:
        completion = ask(JUDGE_MAX_TOKENS)
    except CacheMissError:  # offline: a cut-off first reply was never cached
        completion = ask(RETRY_MAX_TOKENS)
    if completion.finish_reason not in ("", "STOP"):
        completion = ask(RETRY_MAX_TOKENS)
    try:
        data = json.loads(completion.text)
        label = data["label"]
        if label not in ("correct", "incorrect", "declined"):
            raise ValueError(label)
        return Verdict(
            label, str(data["reason"]), completion.input_tokens, completion.output_tokens
        )
    except (ValueError, KeyError, TypeError) as exc:
        # Never silently score a parse failure (v1 scored them 0.5); fail loudly.
        raise RuntimeError(f"judge returned unparseable output: {completion.text[:200]!r}") from exc
