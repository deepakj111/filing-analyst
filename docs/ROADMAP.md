# Roadmap: from cited Q&A to a research assistant

The steps that take the system from v2 (cited answers over one filing) to the product in [`PRODUCT.md`](PRODUCT.md). Each step ends in one pull request, and is done only when its checks pass and its results and decisions are written up. The reasons for this direction are in D-031.

**Order.** Steps 1–6 need model calls; step 7 needs none, because every evaluated answer replays from the response cache. The steps that need model calls come first.

**Rules that carry over from v2:**
- a keep rule is written in DECISIONS before each ablation runs;
- comparisons are paired, with 95% intervals;
- a test split runs once, after every dev decision;
- gold answers are checked by machine and never hand-labelled;
- model calls are throttled (`max_concurrency` 2, or 1 for a model that returns 429), and every answer records its cost.

## Step 1: close v2
**Done (tag `v2.0`, D-030):** on the FinanceBench test split, retrieval matches the oracle at 0.91; the whole filing adds +0.03, not significant, at about 8 times the generation cost. Abbreviation expansion kept, the fiscal-year note rejected, the default thinking budget kept. The plan as first written follows.

- Commit the dev arms, thinking-budget and long-context results, with the decisions: abbreviation expansion kept, the fiscal-year note rejected, the default thinking budget kept (D-026, D-030).
- Freeze `fb_test_answers.toml` (abbreviation expansion on the retrieval runs) and commit it before the run.
- Run `fb_test_answers` once: closed-book, oracle, retrieval at 2,000 and 4,000 words, and the whole filing.
- Judge the one unjudged dev answer, then compute adjusted accuracy for dev and test.
- Write up the test results: README, DATA_AND_EVAL, ERROR_ANALYSIS, D-016, D-030.
- Tag `v2.0`. This is the frozen `search_filing` result that later steps must not lose.

**Arm reports rebuilt (2026-12-11, D-026):** the abbreviation and fiscal-year reports were written before dev 00839 was judged, so they paired 50 questions. Rebuilt offline, they pair all 51, with the same wins, losses and decisions.

## Step 2: the analyst set
**Done (2026-12-02):** 296 questions, 100 dev and 196 test, frozen in `analyst_split.json`. Change detection was cut, with the reasons in D-032. The plan as first written follows.

This set is built and split before any agent code runs on it, so no choice can be tuned to its answers.

**Companies.**
- About 30 companies in peer groups of three, across about ten sectors.
- Chosen to include non-calendar fiscal years (for example Walmart, NVIDIA, Apple, Microsoft, Oracle, Costco).
- Chosen to include different XBRL revenue concepts.

**Periods.** FY2023–FY2026, and the most recent quarters.

**Question types, with where the gold comes from:**

| Type | Example | Gold |
|---|---|---|
| Single figure | "Oracle's FY2025 operating income" | XBRL fact |
| Trend | "Costco's revenue growth, FY2023–FY2025" | XBRL facts plus arithmetic |
| Ratio | "Target's FY2024 capex as a share of operating cash flow" | XBRL facts plus arithmetic |
| Peer comparison | "Which of A, B, C had the highest FY2025 gross margin?" | XBRL facts |
| Screening | "Which of these 12 companies had falling operating margin in FY2025?" | XBRL facts, as an exact set |
| Narrative | "Why did NVIDIA's gross margin change in FY2026?" | Quotes from MD&A, put through the D-024 checks |
| Earnings release | "Walmart's Q3 FY2026 revenue, from the earnings release" | The same quarter's XBRL in the later 10-Q; dropped if they don't match |
| Change detection | "Which risk-factor headings did X add since last year?" | The difference between the two years' Item 1A headings, computed mechanically |
| Unanswerable, false premise | A metric the company doesn't report; a wrong premise | Mechanical absence checks, as in `edgar_narrative` |

**Checks.**
- Every XBRL gold value must appear in its filing's text. That's the same check `check_edgar_questions` runs, and it catches concept and sign mistakes.
- Narrative questions go through the same mechanical checks and third-model review as the current EDGAR narrative set.

**Size and split.**
- About 300 candidates, about 240 after the checks.
- About 80 dev and 160 test, stratified by type.
- The split is committed with a fixed seed.

## Step 3: data layer and tools
**Done (2026-12-02):** the EDGAR client, `xbrl_facts`, the filing resolver, `read_section` and `calculator` (D-033), then `search_filing`, its regression check (identical to v2 on all 51 dev questions) and the v2 baseline on analyst dev: 0.94 raw, 0.96 without two gold errors, oracle 0.98 (D-034). The baseline leaves room only on questions that span filings (5 of the 6 misses); step 4's keep rules report that subset separately.
Tools are plain functions with typed inputs and outputs, tested without a model.

**What gets built:**
- **EDGAR access:**
  - lists of filings from the submissions API;
  - fetching a filing;
  - full-text search;
  - the declared user agent, a 10-per-second limit, and a disk cache.
- **On-demand filing index.** Fetch, parse (`ingest/html.py`), chunk and embed a filing the first time it is asked about. The index is cached under a key that includes the parser and chunker versions, which fixes the stale-index limit in D-030, and written atomically.
- **`xbrl_facts`.** Company facts for the set's companies are loaded into DuckDB. There's a read-only SQL interface, and a small concept map for metrics with several concepts (revenue, operating income, capex).
- **`read_section`.** Splits a 10-K into its Items, and notes where they can be found.
- **`calculator`.** Named inputs, recorded steps.

**Regression check.** `search_filing` must reproduce the v2 FinanceBench dev retrieval numbers when given the right filing.

**Baseline.** The v2 pipeline, single-shot with the router, plus closed-book, on the analyst dev split. This is the number the agent has to beat.

## Step 4: one agent with tools
**Tool arms done (2026-12-03, D-035):** the agent beats the pipeline on peer and screen questions (12 of 12 against 8) at about 6 times the cost. Working default: `xbrl_facts`, `search_filing`, `calculator`. Step limit: 6. FinanceBench dev regression met (47/51 against 48/51). Done.

**The loop.**
- Gemini function calling over the five tools.
- A step limit, a token budget and a time limit per question.
- A trace of every call: arguments, result size, latency and cost.

**Caching.** The response cache key includes the full message history, tool results included, so an agent run replays exactly.

**Ablations on analyst dev,** each with a keep rule written first:
1. tools: XBRL only, text search only, both, and `read_section` in place of search. This answers whether retrieval still earns its place (PRODUCT.md);
2. the step limit.

**Regression check.** The agent on FinanceBench dev must not score lower than v2's single-shot pipeline, compared on paired intervals.

## Step 5: agent techniques, each tried against a keep rule (D-036)
**Why a harder set first.** The single agent scores 0.99 on analyst dev (D-035), so accuracy there cannot show a gain. Step 5 begins with a harder dev set from the same automatic builders (more companies per question, more years), frozen before any technique runs. Techniques are also judged on measures that aren't saturated: faithfulness of cited figures, cost and latency.

**Stress set, done:** 60 questions. Before any technique the agent scores 0.77 at 6 steps and 0.85 at 12, the pipeline 0.07; `xbrl_facts` is kept by the rule (D-036).

**Candidates, tried one at a time against the single agent, kept only if the rule in D-036 is met:**
1. **Verifier: kept** (D-036). Confirmed figures 84.5% → 93.5% on stress, no change in judged accuracy, about 20% more cost. Every amount in an answer is checked against the fact or page it cites. One that fails is sent back to the model once, to correct, cite or drop; any left unconfirmed are listed with the answer (D-048). Measured on accuracy, the share of figures confirmed, and cost. A later negative control (D-046) found the check confirms by chance under 1% of precise figures (0.96% on dev and stress) but 40% of round ones; neither stress run states a round figure, so this result stands.
2. **Orchestrator with parallel workers: kept** (D-036). Stress 46 → 55 of 60 (51 for a 12-step single agent), at about five times the cost and three times the latency of the 6-step agent. For peer comparison and screening: one worker per company, the orchestrator combines them. Measured on accuracy, latency and cost.
3. **Plan-then-execute: not kept** (D-036). 55 of 60 on stress against 56 without it, at about 9% more cost. Code and findings in [`experiments/`](../experiments/README.md).
4. **Critic pass: kept** (D-036). Stress 56 → 59 of 60, nothing lost elsewhere, about a quarter more input tokens. Since 2026-12-06 its revisions cite their sources and go through the verifier, with the same result.
5. **Self-consistency: not tried** (D-036). With one stress question left wrong it could not meet the keep rule.

Techniques that don't meet their rule are removed, and the write-up says what they cost.

**Review before the freeze (2026-12-06, D-036):** the FinanceBench faithfulness figures were misread and are corrected; each eval config now names its judge; model calls in flight are capped; and the critic's revision is checked by the verifier, under a rule written before that run.

## Step 6: freeze and test
**Analyst test done (2026-12-07, D-037):** final agent 0.995 against the pipeline's 0.934 (11 wins, 0 losses, p = 0.001) and the single agent's 0.985 (2 wins, not significant). The Finance Agent Benchmark questions are run as a labelled extension (D-038): the frozen agent with EDGAR-wide tools as of 2026-03-31 and a rubric grader. Run once: score 47.2 of 100 [33.5, 60.9], 9 of 27 meeting every must-pass criterion; 20 answers stopped at the 6-step limit, and the 7 price questions can only be declined in part. A later review found that the analyst set's numeric gold is a row the agent's `xbrl_facts` serves: its queries returned every gold value on 145 of 156 such test questions, so the score shows finding the right rows, not reading them from text (D-044).

- Freeze the agent configuration and commit it, with its judge (`gemini-3.1-pro-preview`) named in the config.
- Run the analyst test split once: the v2 single-shot baseline and the final agent, plus whatever the keep rules leave open.
- **Finance Agent Benchmark, public questions (27):**
  - First, list the companies and filings they need. The corpus covers 33 companies, and the questions are graded by a rubric, so a loader, the missing filings and a grader may be needed. Scope this before running anything.
  - Run our agent.
  - Run the published reference harness with the same model, if a 3-question trial shows its cost per question is reasonable. **Cut** (D-038): it needs keys for a paid EDGAR API and a web search API. It was first on the list of cuts below.
  - Report the result as a reference, not a leaderboard score: the leaderboard uses a private test set.
- Write up: README, DATA_AND_EVAL, ERROR_ANALYSIS for the agent's misses, and the decisions.

## Step 7: product surface (no model calls)
**API and pages done (2026-12-07, D-039):** `/ask`, `/compare` and `/screen` run the final agent, built by the same function as the eval runner, and the pages show each answer's citations, calculations, checks and trace. Through the API in replay mode, 188 of the 196 analyst test answers come back identical; the other 8 had a model turn the cache did not store, and return 503. `/diff` and `/brief` are not built: change detection was cut (D-032), and no brief was ever evaluated.

**Load test and `SCALING.md` done (2026-12-07, D-040):**
- One process passes at up to 32 clients: every response is identical to the evaluation.
- The test found each XBRL query reopening the database; fixing that cut the single-client median from 174 ms to 49 ms.
- Four workers per container failed 7 of 9 runs: workers stall for a reason not yet found, and uvicorn killed them or a query ran past its time limit. The image runs one process.

**Verifier time-outs done (2026-12-07, D-041):** a facts query that times out in the verifier leaves its figure unconfirmed instead of returning 500, the bug the load test found. Replay unchanged: 188 identical, 8 return 503. An eval row names any fact whose look-up timed out.

**README and walkthrough done (2026-12-07):** the README leads with the product and the three levels of evaluation; [`WALKTHROUGH.md`](WALKTHROUGH.md) is the script for the recorded demo, run in replay mode. The recording itself is made from that script.

**Replay bundle done (2026-12-08, D-042):** what a replay of the analyst test answers reads, 181 MB, put on a GitHub release and fetched with one command, so the demo runs without the author's `data/`. From an empty data directory with only the bundle, replay gives 188 identical and 8 returning 503. From a fresh clone with only the bundle, the compose stack serves the same answers over HTTP.

**Decline precision measured (2026-12-08, D-043):** from the saved rows of every analyst run, with no model calls. The final agent declines the 9 unanswerable test questions and no answerable one, as judged; the pipeline also declines 11 answerable ones. Found: the agent's `answerable` flag, which sets the status the API shows, is false on only 1 of the 9. Not fixed yet: a fix needs its own rule. A status read from the answer's first sentence was tried with a rule written first and failed it on test, 7 of the 9 caught and one correct answer marked declined (D-045); the next attempt has to change the model's side.

**README demo and page fix done (2026-12-09, D-039):** the README opens with what was built, what was found and what is next, then a GIF of a replayed Compare answer. Recording it showed the pages drew most answers wrongly, since Streamlit read each `$` as the start of a formula; the pages now show amounts as text and keep real formulas. The API's answers, replay and the eval rows are unchanged.

**Exact numeric scorer fixed (2026-12-09, D-047):** an independent review found that the scorer read "$17,152,000,000" as millions and "decreased by 72%" as +72. Fixed, and every committed run rescored offline: 92 labels in 23 analyst runs, all from incorrect to correct, where the judge had already said correct. The final agent's exact score goes from 0.90 to 0.95, and agreement with the judge from 0.934 to 0.985. No keep decision moves.

**Verifier and critic claims measured and corrected (2026-12-10, D-048):** the docs said a figure that fails the check is corrected or removed; it is sent back once, and whatever comes back ships, with the unconfirmed figures listed. On test, 40 of the final agent's 196 answers keep at least one unconfirmed amount, one flagged critic revision shipped, percentages are not checked at all, and a cited fact confirms an amount from any period its filing reports. The frozen agent is unchanged; a fallback for flagged critic revisions, a percentage check and a period check are next, under a rule written first.

**Exact intervals (2026-12-11, D-049):** the analyst test's accuracies are given with Clopper-Pearson intervals, since the percentile bootstrap is too narrow near 100%: the final agent's is 0.972 to 1.000, not 0.985 to 1.000. The README now leads with the paired gain over the pipeline and the outside reference.

The plan as first written follows.

- **API:**
  - `/ask` (agent);
  - `/compare`, `/screen`, `/diff`, `/brief`;
  - every answer with citations, calculation steps, verifier result and cost.
- **UI:** a page per feature, with clickable citations and the trace of each answer.
- **Replay demo.** Every evaluated question answers from the cache, with no cloud credentials. Plus a recorded walkthrough.
- **Load test** of the replay service (p50/p95 under concurrency), and `SCALING.md`: what changes for many users and all of EDGAR.
- **README** rewritten around the product, with the evaluation tiers.

## Priorities

If the scope has to shrink, these go first, in this order:
1. the reference harness run on the public Finance Agent questions;
2. change detection;
3. research briefs;

Not cut: the analyst set, the tools, the single agent with its tool ablation, and the one test run.

## Size

New code goes in a few modules:
- `agent/` (loop, tools, verifier);
- `facts/` (the DuckDB store);
- `ingest/` (sections);
- an EDGAR client.

Each one is reviewed for what it can lose. A component that fails its keep rule is removed, and its result stays in DECISIONS.
