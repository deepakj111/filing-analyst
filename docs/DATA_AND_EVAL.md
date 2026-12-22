# Data and evaluation

What the system searches, which questions it is tested on, and how each result is scored. The counts come from `python -m filing_analyst.evals.corpus_stats` ([`evals/results/corpus_stats.json`](../evals/results/corpus_stats.json)). Results link to their committed run files, and the reasoning behind each choice is in [`DECISIONS.md`](DECISIONS.md).

## Evaluation sets

Four sets, from the retrieval core outward: FinanceBench and the EDGAR set test cited answers about one filing (v2); the analyst set tests the agent; the Finance Agent Benchmark's public questions are an outside reference. The first two side by side:

| | FinanceBench (external benchmark) | EDGAR set (our own) |
|---|---|---|
| Purpose | A comparable, expert-written benchmark | Recent filings (fiscal 2023–26), exact numeric gold, held out |
| Questions | 150: the public open sample | 32 numeric, plus 16 narrative / unanswerable / false-premise |
| Gold answers | Written by finance experts | Numeric: SEC XBRL data. Narrative: model-drafted, machine-verified (D-024) |
| Split | 51 dev / 99 test, fixed (D-009) | None: nothing is tuned on it |
| Scored by | LLM judge | Exact numeric match **and** the LLM judge |

### FinanceBench

The full FinanceBench ([paper](https://arxiv.org/abs/2311.11944)) has 10,231 questions, but only a 150-question sample is public. We use all 150 (D-005). They are published by Patronus AI under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/); the saved answer files repeat the questions and gold answers, with model answers and labels added.

- **Questions.** 150 questions about 32 companies and 84 filings, in three types of 50:
  - `metrics-generated`: compute a figure, e.g. "FY2018 capital expenditure for 3M"
  - `domain-relevant`: questions an analyst would ask
  - `novel-generated`: open-ended ones
- **Split.** A fixed split by question-ID hash, stratified by type: **51 dev** (17 per type) and **99 test** (33 per type). Every choice was made on dev. The test split is run once per kind of result (D-016).
- **Corpus.** The paper's full filing set, not just the 84 filings the questions use:
  - The document list has 361 rows: 360 unique filings from 40 companies (one row is duplicated).
  - It is mostly 10-Ks (269), plus 8-Ks, earnings releases, 10-Qs and annual reports.
  - **358 filings are indexed.** Two Intel 8-K PDFs are unreadable.
  - The index is **135,542 chunks** of about 256 words, and every question searches all of it, routed by company and fiscal year (D-013). That is the paper's harder "shared store" setting.

### EDGAR set

- **Corpus.** **12 10-Ks**: three years each for NVIDIA, Netflix, UnitedHealth Group and Walmart. They are fetched as HTML from SEC EDGAR, split into **989 pages**, and indexed as **3,157 chunks** (D-021).
- **Numeric questions (32).** They cover revenue and net income (8 each), plus diluted EPS, operating cash flow, revenue growth and operating margin (4 each). The gold values come straight from SEC XBRL data, from the same filing (D-020, D-021).
- **Narrative, unanswerable and false-premise questions.** 18 candidates were drafted by a model, each grounded in verbatim quotes or a checked absence pattern:
  - **All 18 pass the mechanical checks** ([`narrative_check.json`](../evals/results/edgar/narrative_check.json)).
  - **16 pass the third-model review** ([`narrative_review.json`](../evals/results/edgar/narrative_review.json)): 11 narrative, 3 unanswerable and 2 false-premise.
  - The 2 that fail are dropped, not edited:
    - 003 calls two customers "the largest", which the filing doesn't say.
    - 006 gives a date the quote doesn't contain.

### Analyst set (built for the agent, D-031, D-032)

296 questions over 111 10-Ks and 32 earnings releases from 33 companies, fiscal 2023–2026. They are split 100 dev and 196 test before any agent code exists. No question or gold answer is written by hand or by a model:

| Type | How the gold is made |
|---|---|
| single, trend, ratio, peer, screen | XBRL values as reported in a named 10-K, kept only if printed in it |
| earnings release | A figure in the 8-K Exhibit 99.1 that matches the later 10-Q's XBRL |
| unanswerable | The XBRL concepts are absent and the filing never names the line |
| false premise | The XBRL change runs the other way by 5% or more |
| narrative | An MD&A driver sentence, passed by a third-model review |

**The agent's tool serves the gold's source (D-044).** `xbrl_facts` holds the same company-facts snapshot the numeric gold was built from, with the same fiscal-year labels, and the latest 10-Q that release gold comes from. On 145 of the 156 test questions whose gold is an XBRL row, the final agent's own queries returned every gold value, 12 of the 21 release questions among them ([`gold_exposure/analyst_test.json`](../evals/results/gold_exposure/analyst_test.json)). Scores on these questions show that the agent finds and combines the right rows; they can't show an error that the gold and the store share. The Finance Agent Benchmark, with rubrics written by people and a store as of a fixed date, has no such link.

Fiscal years use each company's own naming: Target's fiscal 2024 ended February 1, 2025. SEC's own label is wrong for Salesforce's latest 10-K, and the set records it. Dev results are in D-034 to D-036; the one test run is in D-037 and below.

**What the set covers.** Of the 196 test questions, 26 compare or screen several companies. The rest are about one company, and most of those are lookups of one or two reported figures. Peers and screens are scored on the companies named, not on each figure beside them: `analyst_screen_006` is marked correct and holds one wrong revenue figure (D-048). Questions are built from templates, and dev and test share companies and templates. Leverage, returns on capital, tax and working capital are not covered.

**Fiscal labels are not calendar dates.** `analyst_peer_009` compares NVIDIA's fiscal 2024, which ended in January 2024, with AMD's, which ended in December 2024. The gold follows the labels. The Compare and Screen pages warn when year ends are over a quarter apart (D-050).

**Known gold errors** are listed in [`analyst_gold_errors.json`](../evals/datasets/analyst_gold_errors.json): three found on dev (one of them a test question), left out of every paired comparison, and one found among the test misses (D-037), left out only of a figure marked adjusted. The gold is never edited.

**The stress set** (60 questions, D-036) is a harder dev set from the same builders and checks, made once the agent scored 0.99 on analyst dev. Each question covers 5 to 11 companies: peer comparisons, screens, one-year changes and group ratios. It was frozen with fingerprints before any technique ran, and every agent technique was kept or removed on it. It is a development set, now close to its ceiling.

### Finance Agent Benchmark public questions (outside reference, D-038)

The 27 public questions of the Finance Agent Benchmark (Vals AI, v2.1), downloaded to `data/finance_agent/` and not tracked, since the dataset's page declares no license. They name 41 companies, 5 of them in the analyst corpus, and need 10-Ks, 10-Qs and 8-K exhibits; 7 also need stock prices, a group fixed before the run. Each question has a rubric of 3 to 14 criteria, with severity weights and a must-pass flag on some.

- **Tools as of a fixed date.** The agent sees EDGAR as it stood on 2026-03-31: no later filing is listed or searched, and later XBRL facts are deleted from a separate facts store. A re-run months later sees the same filings.
- **Rubric grading.** One call per answer to `gemini-3.1-pro-preview` returns met or not met for each criterion (`evals/rubric.py`). The score is the severity-weighted share met; "all must-pass" is whether every must-pass criterion is met. The file has no reference answers, and the benchmark's own grader is not public.
- **What is committed.** Question numbers, types, answers, verdicts and costs, in [`evals/results/finance_agent/final/`](../evals/results/finance_agent/final/summary.json). The question text, rubric text and the grader's reasons, which quote the criteria, stay in `data/`; where an answer copies 40 or more characters of its question, the committed copy shows "[question text]" instead.

## How answers are scored

**Retrieval, with no model involved.** Each question has gold evidence pages, and we measure:
- whether a retrieved chunk is on one of them (hit@k, MRR);
- the same with any page that contains the same evidence text (*evidence* metrics, D-014). Annual reports wrap 10-Ks, so the same table appears in several filings.

**Answers, in several settings** (D-018). The same generator (`gemini-3.8-flash`) runs in each:
- **closed-book:** no documents, to measure what the model already knows;
- **oracle:** the gold evidence pages, as a ceiling for generation;
- **retrieval:** the full pipeline, at a 2,000- or 4,000-word context budget;
- **long context:** the whole gold filing in the prompt. On dev it scored 0.96 against 0.94 for the final retrieval setup, with the same answers except one noisy question, at about 10x the generation cost. On test, 0.94 against 0.91: +0.03 [−0.02, +0.08], not significant, at about 8x the cost (D-030).

**The judge** (`judge-v2`) labels each answer *correct*, *incorrect* or *declined*. Until 2026-12-04 it was `gemini-4-argon`, and it is checked two ways:
1. **Cross-model agreement:** κ = 0.94 on 52 dev answers (D-019).
2. **Exact XBRL scores** on every EDGAR numeric answer (D-022). On an unanswerable question, declining counts as correct.

Since then it is `gemini-3.1-pro-preview`, after the cloud project in use began refusing argon. It was accepted by a bar written before grading: it agrees with argon on correct against not correct for 419 of 422 saved answers, and keeps 29 of argon's 30 not-correct labels (D-036). Each eval config names its judge, and every `summary.json` records it. Verdicts of the two judges are never paired in one comparison.

On the analyst test, the exact scorer and this judge agree on correct against not correct for 135 of the final agent's 137 parsed numeric answers (0.985, [`summary.json`](../evals/results/answers/analyst_test/final/summary.json)). That figure follows a fix to the scorer, which had read full dollar amounts such as "$17,152,000,000" as millions (D-047). The rest are limits of the scorer's first-number rule. Answers that hedge between two values are accepted by the judge and failed by the scorer, which is why the scorer is reported beside the judge.

**Faithfulness of an agent's figures** (D-036) is scored by a program, not a model: the share of money amounts and large counts in an answer that appear on a page it cites, or in the XBRL fact it cites, at the precision written. A cited fact counts with every value its filing reports under that concept, whatever the period (D-048). Computed figures count as unconfirmed for every setting alike (`python -m filing_analyst.evals.faithfulness`). A figure written to fewer than 3 significant digits ("$11 million") is too round to check this way: checked against citations about other companies, 32% of them confirm by chance on test, against 0.34% of the rest ([`control_test.json`](../evals/results/faithfulness/control_test.json), D-046). The share is therefore reported over the checkable figures, with round ones counted apart; on test that moves it by 0.2 points at most (final agent 90.0% against 90.2% over all figures).

The metric reads amounts only, as the verifier does: percentages are not checked. What the verifier and critic did on the test runs is counted from the traces in [`check_outcomes_test.json`](../evals/results/faithfulness/check_outcomes_test.json) (D-048). For example, 40 of the final agent's answers ship with an unconfirmed amount, and 501 of its 718 percentages equal a calculator result.

**Disputed gold.** Three FinanceBench gold answers are disputed (Pfizer 00283: an arithmetic error; PayPal 00080: a non-standard definition; Boeing 00585: both tax-rate signs reversed, found by the gold check below). They are listed with the filing text in [`gold_disputes.csv`](../evals/gold_disputes.csv). The gold is never edited. Raw accuracy and adjusted accuracy, with the disputed answers re-judged against the corrected answer, are reported side by side (`python -m filing_analyst.evals.adjusted`):
- **Dev:**
  - retrieval at 4,000 words goes from 0.92 raw to 0.96 adjusted ([`fb_dev_answers.json`](../evals/results/adjusted/fb_dev_answers.json)), as 00080 and 00283 turn correct;
  - the oracle goes from 0.94 to 0.98;
  - 2,000 words goes from 0.88 to 0.90, where only 00080 turns;
  - closed-book is unchanged.
- **Test:** unchanged, since none of the three disputes is a test question ([`fb_test_answers.json`](../evals/results/adjusted/fb_test_answers.json)). Two test questions the gold check flags (00790, 02419) are not filed disputes, so their raw scores stand.

**Adjusted accuracy is biased upward.** The first two disputes were found by reviewing our own misses, and a gold error behind an answer we got "right" is never reviewed that way. So adjustment can only raise the score. Raw accuracy is the headline; adjusted is context. To estimate benchmark noise without that bias, a flag-only gold check reviews all 150 gold answers the same way, missed or not (`python -m filing_analyst.evals.gold_check`). It never changes a score or the gold. It flagged 34 of 150 (22.7%), including both known disputes. Most flags are about completeness, definitions or thin evidence; the filing clearly contradicts the gold in 3 (2%), one of them new: Boeing 00585, where the gold reverses the signs of the tax rates the 10-K reports. That one sits behind an answer we got right, so only a symmetric check could find it. Groups and reasons: D-029 and [`gold_check_flags.csv`](../evals/analysis/gold_check_flags.csv).

**Statistics.** Every rate has a 95% bootstrap interval, and comparisons are paired on the same questions (D-010). Near 100% the percentile bootstrap is too narrow, so the analyst test's accuracies are given with exact (Clopper-Pearson) intervals ([`intervals/analyst_test.json`](../evals/results/intervals/analyst_test.json), D-049). At 51 or 99 questions, single misses are cases, not rates. At about 90% accuracy, a 99-question interval is roughly ±6 points.

## Results so far

| Set | Setting | Result | Run |
|---|---|---|---|
| Analyst test (196), run once (D-037) | v2 pipeline | 0.934 correct [0.889, 0.964] | [`rag_w4000`](../evals/results/answers/analyst_test/rag_w4000/summary.json) |
| | Oracle | 0.980 [0.949, 0.994] | [`oracle`](../evals/results/answers/analyst_test/oracle/summary.json) |
| | Single agent with verifier | 0.985 [0.956, 0.997] | [`agent_verify`](../evals/results/answers/analyst_test/agent_verify/summary.json) |
| | Final agent (workers, verifier, critic) | 0.995 [0.972, 1.000]; against the pipeline +0.056 [+0.026, +0.087], 11–0 | [`final`](../evals/results/answers/analyst_test/final/summary.json) |
| Analyst test, peers and screens (26) | Table look-up, no model (D-050) | 26 of 26, as the final agent | [`table_baseline`](../evals/results/table_baseline/analyst_test.json) |
| Analyst stress (60), dev | One call, 4,000 words per company (D-051) | 57 of 60, against 59 for the final agent | [`rag_w4000_per_company`](../evals/results/answers/analyst_per_company/rag_w4000_per_company/summary.json) |
| Finance Agent Benchmark public (27), run once (D-038) | Final agent, EDGAR-wide tools | score 47.2 of 100 [33.5, 60.9]; all must-pass 9 of 27; without the 7 price questions 52.3 [34.9, 68.9] | [`final`](../evals/results/finance_agent/final/summary.json) |
| FinanceBench test (99) | Retrieval, shared index, routed | evidence hit@5 0.92, MRR@20 0.63, before abbreviation expansion | [`fb_test_shared/final_routed`](../evals/results/retrieval/fb_test_shared/final_routed/summary.json) |
| FinanceBench test (99), run once | Closed-book | 0.53 correct [0.42, 0.63] | [`closed_book`](../evals/results/answers/fb_test_answers/closed_book/summary.json) |
| | Oracle | 0.91 [0.85, 0.96] | [`oracle`](../evals/results/answers/fb_test_answers/oracle/summary.json) |
| | Retrieval, 2,000 words | 0.84 [0.76, 0.91] | [`rag_w2000`](../evals/results/answers/fb_test_answers/rag_w2000/summary.json) |
| | **Retrieval, 4,000 words** (final) | **0.91** [0.85, 0.96]; 0.89 counting 3 cut-off replies as wrong | [`rag_w4000`](../evals/results/answers/fb_test_answers/rag_w4000/summary.json) |
| | Long context | 0.94 [0.89, 0.98], at about 8x the generation cost | [`full_filing`](../evals/results/answers/fb_test_answers/full_filing/summary.json) |
| FinanceBench dev (51) | Closed-book | 0.59 correct [0.45, 0.73] | [`closed_book`](../evals/results/answers/fb_dev_answers/closed_book/summary.json) |
| | Oracle | 0.94 [0.86, 1.00] | [`oracle`](../evals/results/answers/fb_dev_answers/oracle/summary.json) |
| | Retrieval, 2,000 words | 0.88 [0.78, 0.96] | [`rag_w2000`](../evals/results/answers/fb_dev_answers/rag_w2000/summary.json) |
| | Retrieval, 4,000 words | 0.92 [0.84, 0.98] | [`rag_w4000`](../evals/results/answers/fb_dev_answers/rag_w4000/summary.json) |
| EDGAR numeric (32) | Closed-book | 5/32 correct, 27 declined | [`closed_book`](../evals/results/answers/edgar_numeric_answers/closed_book/summary.json) |
| | Oracle | 32/32 | [`oracle`](../evals/results/answers/edgar_numeric_answers/oracle/summary.json) |
| | Retrieval, 4,000 words | **32/32** | [`rag_w4000`](../evals/results/answers/edgar_numeric_answers/rag_w4000/summary.json) |
| EDGAR narrative (16) | Closed-book | 4/16 correct (0/11 narrative), 12 declined | [`closed_book`](../evals/results/answers/edgar_narrative_answers/closed_book/summary.json) |
| | Oracle | 15/16 | [`oracle`](../evals/results/answers/edgar_narrative_answers/oracle/summary.json) |
| | Retrieval, 4,000 words | **16/16** | [`rag_w4000`](../evals/results/answers/edgar_narrative_answers/rag_w4000/summary.json) |

**What EDGAR numeric adds:**
- **The model doesn't know these filings.** Closed-book gets 5 of the 8 questions on the older filings (FY2024–25 headline revenue and net income) and 0 of the 24 on the newest, while retrieval gets all 32. Retrieval's value here isn't the model remembering the filings (the control planned in D-018).
- **The judge agrees with the exact XBRL score on all 96 answers.** No run produced a wrong number, though. So this shows agreement on correct answers and declines; it doesn't yet show the judge catches a wrong number.

**What EDGAR narrative adds** (16 machine-verified questions, so single cases, not rates; 16/16 still has a one-sided 95% lower bound of about 0.83):
- **Retrieval answers all 11 narrative questions; closed-book declines all 11.** This matches the numeric set: the model doesn't know these filings.
- **Retrieval beat the oracle, and the reason is the oracle, not retrieval.** Two unanswerable questions (014, 016) have no gold evidence page, since the answer is nowhere in the filing. Their oracle context is therefore empty, and with no excerpts the generator uses the closed-book prompt (summaries count these rows as `no_context`). Without a filing in front of it, the model reasoned from its training cutoff ("2025 hasn't happened yet"). On 014 the judge marked that incorrect; on 016 it counted as a decline, which scores as correct on an unanswerable question. With retrieved pages, the model said the filing doesn't report the figure, which is the gold. So on questions about absence, the oracle is not a ceiling.
- **Closed-book's 4 correct answers are not filing knowledge.** They are the 3 unanswerable questions and the Brazil false premise:
  - 015 (NVIDIA fiscal 2027 revenue): "the year hasn't ended" is also the gold's reason.
  - 014 (Netflix memberships): the model knew Netflix stopped reporting memberships in 2025, alongside the wrong claim that 2025 hasn't happened.
  - 016 (UnitedHealth guidance): declined because "the 10-K hasn't been filed", which is the wrong reason. A decline scores as correct on an unanswerable question.
  - 017 (Walmart Brazil sales): answered from general knowledge that Walmart sold its Brazil business.
- **The judge is inconsistent on a wrong-reason decline.** Three near-identical "that period hasn't happened yet" answers got three labels: correct (closed-book 014), incorrect (oracle 014) and declined (016, both settings). This affects only answers with no filing in context, never retrieval, but it shows the judge's decline label is not stable when the reasoning is wrong and the conclusion is right.
- **Retrieval put the evidence page in context for all 13 answerable and false-premise questions.** The 3 misses on that metric are the unanswerable questions. Two (014, 016) have no gold page to find. 015 has one (page 5 of NVIDIA's 10-K, a forward-looking line about fiscal 2027), and retrieval missed it. The answer was still right: fiscal 2027 hadn't ended when the 10-K was filed.

**Done on dev (2026-12-01):** the two candidate arms (abbreviation expansion kept, the fiscal-year note rejected; D-026), the thinking budget (default kept) and long context (D-030).

**Done on test (2026-12-01):** the one FinanceBench test-split answer run, with the setup frozen and committed before it ran (`fb_test_answers.toml`), and the miss analysis in [`ERROR_ANALYSIS.md`](ERROR_ANALYSIS.md).

## The retrieval core on FinanceBench

v2 built cited answers about one filing; it is now the agent's `search_filing` tool. Retrieval is dense, with `gemini-embedding-001` over 256-word page-bounded chunks, and each question is routed to the filings of the company and fiscal year it names. Retrieval on the test split, run once with that setup (D-016), before abbreviation expansion was added (D-026):

| Test split (n=99) | Evidence hit@5 | Evidence MRR@20 | Strict hit@5 |
|---|---|---|---|
| Filing known (the analyst picked it) | 0.97 | 0.69 | 0.96 |
| **All 358 filings, routed by company + year** | **0.92** [0.86, 0.97] | **0.63** [0.56, 0.70] | **0.88** |
| All 358 filings, no routing | 0.90 | 0.61 | 0.84 |

*Strict* counts only FinanceBench's gold page; *evidence* also counts a page in another filing that holds the same evidence (D-014).

**Tried on dev**, with paired intervals in DECISIONS:
- 256-word chunks beat whole pages and 512-word chunks at a fixed context budget (D-011).
- BM25 and hybrid search lowered ranking quality, even with a finance-aware analyzer (D-012).
- Routing by company and year gives a small gain that replicated on test: evidence MRR +0.023 [+0.005, +0.050] on dev, +0.025 [+0.007, +0.049] on test (D-013, D-016).
- Open cross-encoder rerankers (MS MARCO MiniLM, TinyBERT) lowered evidence MRR from 0.70 to 0.33–0.42 by demoting financial-statement tables (D-015).
- Abbreviation expansion fixed the miss it was built for and lost nothing, so it was kept; a fiscal-year note passed its rule on one noise flip and was rejected (D-026).

**Answers on the test split** (D-030), from retrieval with abbreviations spelled out in the query and 4,000 words of context, paired with each other setting on the same questions ([`test_settings.json`](../evals/results/compare/test_settings.json)):
- **Retrieval against closed-book:** +0.38 [+0.28, +0.48]. Closed-book is wrong on 32% of the questions it answers, retrieval on 5%.
- **Retrieval against the oracle:** the same score, with 3 questions each way.
- **4,000 words against 2,000:** +0.07 [+0.02, +0.12], 7 questions to none.
- **The whole filing against retrieval:** the whole filing scores 0.03 more [−0.02, +0.08], 5 questions won to 2 lost, McNemar p = 0.45, at about 8 times the generation cost and 1.6 times the median latency.

The 9 test misses are 4 questions whose gold the gold check flags, 2 that name no company or no year, 1 retrieval miss and 2 of Ulta's fiscal-year naming; none is an arithmetic error ([`ERROR_ANALYSIS.md`](ERROR_ANALYSIS.md)).
