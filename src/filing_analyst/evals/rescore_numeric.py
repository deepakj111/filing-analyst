"""Score the committed answers again with the current numeric scorer (D-047).

    python -m filing_analyst.evals.rescore_numeric

The numeric scorer reads only an answer's text, so a fix to it needs no model call:
every committed run's `numeric_label` is recomputed, its summary rebuilt from the rows,
and every paired comparison that names a changed run (and its keep decision) rebuilt. What changed
goes to evals/results/numeric_rescore.json; nothing else in the files moves. Run again
with nothing left to change, it leaves that report as it is.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from filing_analyst.datasets import analyst_set, analyst_stress, edgar_questions
from filing_analyst.evals.answers import RESULTS_DIR, NumericGold, summarize
from filing_analyst.evals.compare import OUT_DIR as COMPARE_DIR
from filing_analyst.evals.compare import compare_pair, keep, load
from filing_analyst.evals.numeric import score

REPORT = RESULTS_DIR.parent / "numeric_rescore.json"


def numeric_gold() -> dict[str, NumericGold]:
    items = analyst_set.for_split("dev") + analyst_set.for_split("test") + analyst_stress.load()
    gold: dict[str, NumericGold] = {
        q["id"]: g for q in items if (g := analyst_set.numeric_gold(q)) is not None
    }
    gold.update({q.id: q for q in edgar_questions.load_questions()})
    return gold


def rescore_run(run: Path, gold: dict[str, NumericGold]) -> dict[str, Any] | None:
    """Relabel one run in place; its changes, or None when nothing changed."""
    rows = [json.loads(line) for line in (run / "answers.jsonl").read_text().splitlines()]
    changed = {}
    for r in rows:
        if "numeric_label" not in r:
            continue
        g = gold[r["id"]]
        label = score(r["answer"], r.get("answerable_flag") is False, g.value, g.unit, g.tolerance)
        if label != r["numeric_label"]:
            changed[r["id"]] = {"from": r["numeric_label"], "to": label, "judge": r["label"]}
            r["numeric_label"], r["numeric_correct"] = label, 1.0 if label == "correct" else 0.0
    if not changed:
        return None
    summary = json.loads((run / "summary.json").read_text())
    before = summary["results"]
    after = summarize(rows, summary["models"]["generator"], summary["models"]["judge"])
    summary["results"] = after
    summary["numeric_rescore"] = str(REPORT)
    lines = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    (run / "answers.jsonl").write_text(lines, encoding="utf-8")
    (run / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return {
        "changed": changed,
        "numeric_correct": [before["numeric_correct"]["mean"], after["numeric_correct"]["mean"]],
        "judge_agrees_with_numeric": [
            before.get("judge_agrees_with_numeric"),
            after.get("judge_agrees_with_numeric"),
        ],
    }


def rebuild_comparison(path: Path, rescored: set[str]) -> dict[str, Any] | None:
    """Rebuild a compare report that names a rescored run; what moved, or None.

    The judge's half of each pair must come out as committed: if it doesn't, the report
    no longer describes these runs, and rebuilding it would hide that.
    """
    report = json.loads(path.read_text())
    if not any(run in rescored for name in report["pairs"] for run in name.split(":")):
        return None
    describe = report["decision"] is None
    pairs = {}
    for name, old in report["pairs"].items():
        base, arm = name.split(":")
        leave_out = frozenset(old.get("left_out", []))
        new = compare_pair(load(base), load(arm), describe=describe, leave_out=leave_out)
        if new["correct"] != old["correct"]:
            raise SystemExit(
                f"{path}: {name} no longer matches its judge counts (runs are "
                "already rescored; `git checkout evals/results` to start over)"
            )
        pairs[name] = new
    if pairs == report["pairs"]:
        return None
    decision = None if describe else keep(pairs)
    moved = {
        name: {
            "wins": [old["numeric_correct"]["wins"], pairs[name]["numeric_correct"]["wins"]],
            "losses": [old["numeric_correct"]["losses"], pairs[name]["numeric_correct"]["losses"]],
        }
        for name, old in report["pairs"].items()
        if old.get("numeric_correct") != pairs[name].get("numeric_correct")
    }
    out = {"numeric_correct": moved, "decision": [report["decision"], decision]}
    report["pairs"], report["decision"] = pairs, decision
    path.write_text(json.dumps(report, indent=2) + "\n")
    return out


def main() -> None:
    gold = numeric_gold()
    runs = {
        f"{run.parent.name}/{run.name}": change
        for run in sorted(p.parent for p in RESULTS_DIR.glob("*/*/summary.json"))
        if (change := rescore_run(run, gold)) is not None
    }
    comparisons = {
        path.stem: change
        for path in sorted(COMPARE_DIR.glob("*.json"))
        if (change := rebuild_comparison(path, set(runs))) is not None
    }
    if not runs and not comparisons:
        print("every committed numeric label matches the scorer; nothing to rescore")
        return
    report = {"decision": "D-047", "runs": runs, "comparisons": comparisons}
    REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print(f"{len(runs)} runs and {len(comparisons)} comparisons changed; see {REPORT}")


if __name__ == "__main__":
    main()
