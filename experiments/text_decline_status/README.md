# A "declined" status read from the answer's text

**Idea.** The API shows "declined" only when the agent sets its `answerable` flag to false, and the final agent did that on 1 of the 9 unanswerable test questions, though all 9 answers say the figure is not reported (D-043). This rule also reads the answer's first sentence. The answer declines when that sentence says the figure is absent ("does not report", "not applicable", "cannot be calculated", ...), states no figure, and the answer doesn't turn to one ("but" in the sentence, or a next sentence opening with however, but, that said or instead). It needs no model call and changes no recorded answer.

**Verdict: not kept (2026-12-08, [D-045](../../docs/DECISIONS.md)).** Built on the analyst dev and stress rows only, then scored once on the final agent's test rows against a keep rule written first:

| | Development rows (25 agent runs) | Final agent, test split | Keep rule |
|---|---|---|---|
| Unanswerable answers shown as declined | 84 of 85 (flag alone: 69) | 7 of 9 (flag alone: 1) | at least 8 of 9 |
| Answers judged correct shown as declined | 0 of 2,095 answerable rows | 1 (`analyst_ratio_020`) | none |

**Why it failed.** Both failures are about meaning, not wording:
- Oracle (`analyst_unanswerable_001`) and Johnson & Johnson (`_005`) state the absence, then go on with "Instead, the company reports ...". The rule read "instead" as turning to an answer.
- Apple (`analyst_ratio_020`) says it reports no figure labeled free cash flow, then computes it, as the question asked. The first sentence alone looks like a decline.

Whether an answer that opens "X does not report Y" goes on to give Y is the part a pattern can't settle. Adding "instead" back or excluding "labeled" would fit the test rows, which the rule forbids.

**What to try next time.** Make the decline explicit where it is decided: a separate field in the final-answer tool ("the filings do not contain the figure asked for") with its own description, or a classifier call over the question and answer. Either is a model change, so it needs its own run on dev and a new test run.

**Code and results.**
- [`rule.py`](rule.py): the rule as scored.
- The wiring (in `api.status_of` and `evals/declines.py`, with tests) is in commit `136ac11`; check it out to score it again with `python -m filing_analyst.evals.declines`.
- That scoring, as written by the command: [`declines/text_rule_d045.json`](../../evals/results/declines/text_rule_d045.json). There, `flag` is the flag alone, as in D-043, and `status` is the rule's status.
- The development counts, and the three test rows it gets wrong with the sentence it read: [`declines/text_rule_d045_detail.json`](../../evals/results/declines/text_rule_d045_detail.json), from `uv run python experiments/text_decline_status/rule.py`.
