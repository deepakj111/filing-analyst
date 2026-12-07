"""Rubric grading for the Finance Agent Benchmark questions (D-038).

One call per answer: the grader sees the question, the numbered criteria and the answer,
and says for each criterion whether the answer meets it. The benchmark's own grader is not
public, so scores here are a reference, not the benchmark's.

- score: the severity-weighted share of criteria met, 0 to 100;
- all must-pass: whether every must-pass criterion is met (true when a question has none).
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from filing_analyst.datasets.finance_agent import Criterion
from filing_analyst.llm import LLM, CacheMissError, Completion

RUBRIC_VERSION = "rubric-v1"

SYSTEM = """You grade an answer to a financial research question against a rubric.

For each numbered criterion, decide whether the answer meets it:
- Met: the answer states what the criterion requires. Wording may differ. A number may
  differ only by rounding to the precision the criterion gives, and equivalent forms count
  ("$1,577 million" = "$1.577 billion").
- Not met: the answer leaves it out, states something else, hedges between options, or
  only says the information is unavailable. A wrong figure does not meet a criterion
  because the method was right.
- A criterion that forbids something is met when the answer does not do it.

Judge only what the answer says, not what it might have meant. Grade every criterion,
in order, with a short reason."""

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "criteria": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "number": {"type": "integer"},
                    "met": {"type": "boolean"},
                    "reason": {"type": "string"},
                },
                "required": ["number", "met", "reason"],
            },
        }
    },
    "required": ["criteria"],
}

MAX_TOKENS = 4096
RETRY_MAX_TOKENS = 16384


@dataclass(frozen=True)
class Grade:
    met: tuple[bool, ...]
    reasons: tuple[str, ...]
    input_tokens: int
    output_tokens: int


def build_prompt(question: str, criteria: Sequence[Criterion], answer: str) -> str:
    listed = "\n".join(f"{i}. {c.text}" for i, c in enumerate(criteria, 1))
    return f"Question:\n{question}\n\nCriteria:\n{listed}\n\nAnswer:\n{answer}"


def parse(text: str, n: int) -> tuple[tuple[bool, ...], tuple[str, ...]]:
    """The verdicts, in criterion order; fails loudly unless each criterion has one."""
    try:
        items = json.loads(text)["criteria"]
        by_number = {int(x["number"]): x for x in items}
        if sorted(by_number) != list(range(1, n + 1)) or len(items) != n:
            raise ValueError(f"expected criteria 1 to {n}, got {sorted(by_number)}")
        rows = [by_number[i] for i in range(1, n + 1)]
        if not all(isinstance(r["met"], bool) for r in rows):
            raise ValueError("met must be true or false")
        return tuple(r["met"] for r in rows), tuple(str(r["reason"]) for r in rows)
    except (ValueError, KeyError, TypeError) as exc:
        raise RuntimeError(f"grader returned unusable output: {text[:200]!r}") from exc


def grade(
    llm: LLM, question: str, criteria: Sequence[Criterion], answer: str, *, model: str
) -> Grade:
    def ask(max_output_tokens: int) -> Completion:
        return llm.generate(
            build_prompt(question, criteria, answer),
            model=model,
            system=SYSTEM,
            temperature=0.0,
            max_output_tokens=max_output_tokens,
            json_schema=SCHEMA,
        )

    # As the answer judge (D-037): a reply cut off mid-JSON is never cached, and is asked
    # once more with room to finish.
    try:
        completion = ask(MAX_TOKENS)
    except CacheMissError:  # offline: a cut-off first reply was never cached
        completion = ask(RETRY_MAX_TOKENS)
    if completion.finish_reason not in ("", "STOP"):
        completion = ask(RETRY_MAX_TOKENS)
    met, reasons = parse(completion.text, len(criteria))
    return Grade(met, reasons, completion.input_tokens, completion.output_tokens)


def score(criteria: Sequence[Criterion], met: Sequence[bool]) -> float:
    """The severity-weighted share of criteria met, 0 to 100."""
    total = sum(c.severity for c in criteria)
    return 100 * sum(c.severity for c, m in zip(criteria, met, strict=True) if m) / total


def all_must_pass(criteria: Sequence[Criterion], met: Sequence[bool]) -> bool:
    return all(m for c, m in zip(criteria, met, strict=True) if c.must_pass)
