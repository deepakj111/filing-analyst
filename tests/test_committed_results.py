"""Every committed answer summary follows from its committed per-question rows.

This needs no API, cache or data, so it runs in CI. A change to the scoring code
that would move a published number fails here until the results are rebuilt
(`python -m filing_analyst.evals.answers <config> --offline`) and the change is reviewed.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

from filing_analyst.evals.answers import RESULTS_DIR, output_dir, run_judge, summarize

RUNS = sorted(p.parent for p in RESULTS_DIR.glob("*/*/summary.json"))
CONFIGS = Path("evals/configs")


def test_there_are_committed_runs_to_check() -> None:
    assert len(RUNS) >= 10


@pytest.mark.parametrize("run", RUNS, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_summary_matches_its_rows(run: Path) -> None:
    summary = json.loads((run / "summary.json").read_text())
    lines = (run / "answers.jsonl").read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in lines]
    assert len(rows) == summary["questions"]
    models = summary["models"]
    assert summarize(rows, models["generator"], models["judge"]) == summary["results"]


@pytest.mark.parametrize("run", RUNS, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_its_config_names_the_judge_that_graded_it(run: Path) -> None:
    """Re-running a config grades with the judge its committed results used (D-036)."""
    config = CONFIGS / f"{run.parent.name}.toml"
    if not config.exists():
        pytest.skip("no config: an earlier run kept for its record")
    spec = tomllib.loads(config.read_text())
    match = [r for r in spec["run"] if output_dir(run.parent.name, r) == run]
    if not match:
        pytest.skip("run removed from its config; results kept for the record")
    summary = json.loads((run / "summary.json").read_text())
    assert run_judge(spec, match[0]) == summary["models"]["judge"]
