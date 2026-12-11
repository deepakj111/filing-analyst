"""What the verifier and the critic did on a run, read from its saved traces (D-048).

    python -m filing_analyst.evals.check_outcomes analyst_test/final analyst_test/agent_verify

No model call. For each run:
- the verifier: answers it flagged, and whether the model's second reply replaced the
  answer (only a reply with a number in it does);
- the critic: revisions, revisions the verifier flagged, and flagged revisions shipped
  without a second revision;
- the shipped answers: figures nothing they cite confirms (as `faithfulness` checks them),
  and how many of those equal a result or step of a calculator call in the trace;
- percentages, which no check reads: how many equal a calculator result at the precision
  written.

Calculator calls are re-run from their arguments, as the API does (the calculator is
deterministic). A figure is counted as computed when it equals a result or an
intermediate step, in units, thousands, millions or billions.
"""

from __future__ import annotations

import argparse
import json
import re
from typing import Any

from filing_analyst.evals.faithfulness import OUT_DIR, RESULTS, check_row, confirmed
from filing_analyst.tools import calc

# A step is written "3,800 / 2 = 1,900": thousands separators, or an exponent past a million.
_STEP_RESULT = re.compile(r"=\s*(-?[\d,]*\.?\d+(?:e[-+]?\d+)?)\s*$")
_PERCENT = re.compile(r"(?<![\w.,])(-?\d+(?:\.\d+)?)\s?\\?%")


def calculator_values(trace: list[dict[str, Any]]) -> list[float]:
    """Every result and intermediate step of the run's calculator calls."""
    out: list[float] = []
    for t in trace:
        if t.get("tool") != "calculator":
            continue
        args = t.get("args") or {}
        inputs = {
            str(k): v for k, v in (args.get("inputs") or {}).items() if isinstance(v, (int, float))
        }
        try:
            r = calc.calculate(str(args.get("expression", "")), inputs)
        except (ValueError, ArithmeticError):  # the model saw the same error in the run
            continue
        steps = (_STEP_RESULT.search(s) for s in r.get("steps", []))
        out += [float(m[1].replace(",", "")) for m in steps if m]
        if isinstance(r.get("result"), (int, float)):
            out.append(float(r["result"]))
    return out


def percentages(text: str) -> list[tuple[float, float]]:
    """(value, half of the last written digit) for each percentage in `text`."""
    out = []
    for m in _PERCENT.finditer(text.replace("{,}", ",")):
        decimals = len(m[1].partition(".")[2])
        out.append((abs(float(m[1])), 0.5 * 10**-decimals))
    return out


def computed_percentage(value: float, half_step: float, results: list[float]) -> bool:
    """A ratio may be computed as a fraction (0.062) or as a percentage (6.2)."""
    limit = half_step * (1 + 1e-9)
    return any(abs(value - abs(r) * k) <= limit for r in results for k in (1.0, 100.0))


def run_outcomes(rows: list[dict[str, Any]]) -> dict[str, Any]:
    v_flagged: list[str] = []
    v_replaced: list[str] = []
    c_revised: list[str] = []
    c_flagged: list[str] = []
    c_again: list[str] = []
    shipped_flagged: list[str] = []
    with_unconfirmed: list[str] = []
    unconfirmed = computed = 0
    unsupported: dict[str, list[str]] = {}
    pct_stated = pct_computed = 0
    for r in rows:
        if r.get("label") == "error" or r.get("parse_failed"):
            continue
        i, trace = r["id"], r.get("trace", [])
        for t in trace:
            if t.get("verify"):
                v_flagged.append(i)
                if t.get("revised"):
                    v_replaced.append(i)
            if t.get("critic") and t.get("revised"):
                c_revised.append(i)
                if t.get("check"):
                    c_flagged.append(i)
                    (c_again if t.get("revised_again") else shipped_flagged).append(i)
        results = calculator_values(trace)
        _, missing = check_row(r)
        if missing:
            with_unconfirmed.append(i)
            unconfirmed += len(missing)
            magnitudes = [abs(x) for x in results]  # filings print outflows both ways
            left = [f for f in missing if not confirmed(f, magnitudes, [])]
            computed += len(missing) - len(left)
            if left:
                unsupported[i] = [f.text for f in left]
        stated = percentages(r.get("answer", ""))
        pct_stated += len(stated)
        pct_computed += sum(computed_percentage(v, h, results) for v, h in stated)
    return {
        "answers": len(
            [r for r in rows if r.get("label") != "error" and not r.get("parse_failed")]
        ),
        "verifier": {
            "flagged": len(v_flagged),
            "replaced": len(v_replaced),
            "kept_first": sorted(set(v_flagged) - set(v_replaced)),
        },
        "critic": {
            "revised": len(c_revised),
            "revision_flagged": len(c_flagged),
            "revised_again": len(c_again),
            "shipped_flagged": shipped_flagged,
        },
        "shipped": {
            "answers_with_unconfirmed": len(with_unconfirmed),
            "unconfirmed_figures": unconfirmed,
            "computed": computed,
            "not_computed": unconfirmed - computed,
            "not_computed_by_answer": unsupported,
        },
        "percentages": {"stated": pct_stated, "equal_a_calculation": pct_computed},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else "")
    parser.add_argument("runs", nargs="+", help="run directories under evals/results/answers")
    parser.add_argument("--name", default="check_outcomes_test", help="name of the report")
    args = parser.parse_args()
    report = {}
    for run in args.runs:
        lines = (RESULTS / run / "answers.jsonl").read_text(encoding="utf-8").splitlines()
        report[run] = run_outcomes([json.loads(x) for x in lines])
        print(run, json.dumps({k: v for k, v in report[run].items() if k != "shipped"}))
    out = OUT_DIR / f"{args.name}.json"
    out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
