"""The Finance Agent Benchmark's public questions, v2.1 (D-038).

    data/finance_agent/questions.csv   from huggingface.co/datasets/vals-ai/finance_agent

The dataset declares no license, so the file is not tracked, and nothing in the repo
holds its question or rubric text. Questions are numbered in file order (fab_01 to fab_27).
"""

from __future__ import annotations

import ast
import csv
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from filing_analyst.config import get_settings

# Questions that need a stock price, fixed before any run (D-038), by number in file order.
PRICE_QUESTIONS = frozenset({7, 8, 9, 10, 12, 13, 26})
_TICKER = re.compile(r"\b(?:NYSE|NASDAQ|Nasdaq)\s*:\s*([A-Z][A-Z.]{0,5})\b")


@dataclass(frozen=True)
class Criterion:
    text: str
    severity: float
    must_pass: bool


@dataclass(frozen=True)
class Question:
    id: str
    number: int
    question_type: str
    question: str
    criteria: tuple[Criterion, ...]

    @property
    def needs_price(self) -> bool:
        return self.number in PRICE_QUESTIONS

    @property
    def fingerprint(self) -> str:
        """Changes if the question or its rubric changes in a new copy of the file."""
        body = self.question + "".join(
            f"{c.text}|{c.severity}|{c.must_pass}" for c in self.criteria
        )
        return hashlib.sha256(body.encode()).hexdigest()[:16]


def path() -> Path:
    return get_settings().data_dir / "finance_agent" / "questions.csv"


def parse_rubric(text: str) -> tuple[Criterion, ...]:
    items = ast.literal_eval(text)  # the file writes each rubric as a Python literal
    out = []
    for item in items:
        mods = item.get("modifiers") or {}
        out.append(Criterion(str(item["criteria"]), float(mods.get("severity", 1.0)),
                             mods.get("category") == "must_pass"))  # fmt: skip
    return tuple(out)


def load(source: Path | None = None) -> list[Question]:
    source = source or path()
    if not source.exists():
        raise SystemExit(f"{source} not found; download questions.csv from the dataset (D-038)")
    with source.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return [
        Question(
            f"fab_{i:02d}",
            i,
            r["Question Type"].strip(),
            r["Question"].strip(),
            parse_rubric(r["Rubric"]),
        )
        for i, r in enumerate(rows, 1)
    ]


def tickers(question: str) -> list[str]:
    """The tickers a question names, as "NYSE: X" or "NASDAQ: X", in order."""
    return list(dict.fromkeys(m.upper() for m in _TICKER.findall(question)))
