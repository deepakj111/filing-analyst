# Decisions

Short records of design choices: what was decided, what else was considered,
and what evidence would change the decision. Each entry is added when the
decision is made and updated when measurements arrive.

---

## Index

Five that changed the direction: D-001, D-031, D-044, D-050 and D-051.

| | Decision | Outcome |
|---|---|---|
| [D-001](#d-001-rebuild-v1-instead-of-patching-it) | Rebuild v1 instead of patching it | Kept. v1's benchmark was invalid |
| [D-002](#d-002-call-gemini-through-the-google-genai-sdk-directly) | Call Gemini through the google-genai SDK directly | Kept |
| [D-003](#d-003-exact-match-response-cache-no-semantic-cache) | Exact-match response cache; no semantic cache | Kept. Exact replay depends on it |
| [D-004](#d-004-uv-for-packaging-audit-the-lock-file-not-the-environment) | uv for packaging; audit the lock file, not the environment | Kept |
| [D-005](#d-005-financebench-open-sample-is-the-headline-benchmark-with-the-papers-full-filing-set) | FinanceBench open sample is the headline benchmark, with the paper's full filing set | Kept; licence statement corrected |
| [D-006](#d-006-gold-answers-come-from-an-authoritative-source-or-a-human-check-never-only-from-a-model) | Gold answers come from an authoritative source or a human check, never only from a model | Kept |
| [D-007](#d-007-pdf-text-extraction-with-pypdfium2) | PDF text extraction with pypdfium2 | Kept |
| [D-008](#d-008-exact-vector-search-in-memory-no-vector-database-yet) | Exact vector search in memory; no vector database yet | Kept. A filing is about 280 chunks |
| [D-009](#d-009-fixed-devtest-split-of-financebench) | Fixed dev/test split of FinanceBench | Kept |
| [D-010](#d-010-evaluation-protocol) | Evaluation protocol | Kept; exact intervals added in D-049 |
| [D-011](#d-011-chunk-size-256-words-chunks-bounded-by-pages) | Chunk size: 256 words, chunks bounded by pages | Kept over whole pages and 512 words |
| [D-012](#d-012-bm25-and-hybrid-search-rejected) | BM25 and hybrid search: rejected | Rejected: both ranked worse than dense |
| [D-013](#d-013-route-questions-to-filings-by-company-and-fiscal-year) | Route questions to filings by company and fiscal year | Kept: small gain, repeated on test |
| [D-014](#d-014-evidence-level-retrieval-metrics-primary-metric-fixed) | Evidence-level retrieval metrics; primary metric fixed | Kept |
| [D-015](#d-015-reranker-candidates-local-open-cross-encoders-first) | Reranker candidates: local open cross-encoders first | Rejected: evidence MRR fell from 0.70 to 0.33–0.42 |
| [D-016](#d-016-final-retrieval-setup-and-its-one-time-test-split-result) | Final retrieval setup and its one-time test-split result | Test hit@5 0.92 with routing |
| [D-017](#d-017-no-further-reranker-experiments-before-generation) | No further reranker experiments before generation | Kept |
| [D-018](#d-018-answer-generation-and-the-llm-judge) | Answer generation and the LLM judge | Kept: 4,000 words over 2,000 |
| [D-019](#d-019-judge-validation-round-1-cross-model-agreement-gold-disputes-logged) | Judge validation, round 1: cross-model agreement; gold disputes logged | Judges agree at κ = 0.94 |
| [D-020](#d-020-reported-figures-from-sec-companyfacts-with-the-fiscal-year-trap-handled) | Reported figures from SEC companyfacts, with the fiscal-year trap handled | Kept |
| [D-021](#d-021-the-edgar-corpus-and-a-numeric-question-set-with-gold-from-xbrl) | The EDGAR corpus and a numeric question set with gold from XBRL | 12 filings, 32 numeric questions |
| [D-022](#d-022-running-the-edgar-set-same-runner-plus-an-exact-numeric-score) | Running the EDGAR set: same runner, plus an exact numeric score | 32 of 32 with retrieval, 5 of 32 without |
| [D-023](#d-023-narrative-unanswerable-and-false-premise-questions-drafted-with-quotes-kept-only-when-verified) | Narrative, unanswerable and false-premise questions: drafted with quotes, kept only when verified | 16 of 18 drafts kept |
| [D-024](#d-024-the-narrative-set-is-machine-verified-and-human-labels-are-dropped) | The narrative set is machine-verified, and human labels are dropped | Kept: labelled machine-verified everywhere |
| [D-025](#d-025-what-the-dev-error-analysis-changes) | What the dev error analysis changes | Led to D-026 |
| [D-026](#d-026-two-candidate-arms-with-the-keep-rule-fixed-before-they-run) | Two candidate arms, with the keep rule fixed before they run | Abbreviations kept, fiscal-year note rejected |
| [D-027](#d-027-the-api-and-ui-run-the-evaluated-pipeline-and-prove-it-by-replay) | The API and UI run the evaluated pipeline, and prove it by replay | Kept, extended in D-039 |
| [D-028](#d-028-resuming-vertex-ai-calls-after-an-access-cut-off-throttled-in-a-fixed-order) | Resuming Vertex AI calls after an access cut-off: throttled, in a fixed order | Done |
| [D-029](#d-029-every-financebench-gold-answer-is-checked-the-same-way-and-the-check-only-flags) | Every FinanceBench gold answer is checked the same way, and the check only flags | 3 of 150 gold answers contradict the filing |
| [D-030](#d-030-an-end-to-end-review-before-the-test-run-fixes-a-new-run-order-and-what-v2-wont-do) | An end-to-end review before the test run: fixes, a new run order, and what v2 won't do | FinanceBench test 0.91, same as the oracle |
| [D-031](#d-031-the-system-becomes-a-research-assistant-over-sec-filings-and-retrieval-becomes-one-of-its-tools) | The system becomes a research assistant over SEC filings, and retrieval becomes one of its tools | Done |
| [D-032](#d-032-the-analyst-set-design-fixed-before-any-question-is-generated) | The analyst set: design fixed before any question is generated | 296 questions: 100 dev, 196 test |
| [D-033](#d-033-the-agents-tools-plain-functions-with-fixed-contracts-built-and-tested-before-the-agent) | The agent's tools: plain functions with fixed contracts, built and tested before the agent | Done |
| [D-034](#d-034-search_filing-its-regression-check-and-the-v2-baseline-on-analyst-dev) | `search_filing`, its regression check, and the v2 baseline on analyst dev | Baseline 0.94 on dev |
| [D-035](#d-035-one-agent-with-tools-and-the-rules-its-ablations-are-judged-by) | One agent with tools, and the rules its ablations are judged by | XBRL and search kept, whole sections dropped, 6 steps |
| [D-036](#d-036-more-agent-techniques-are-tried-each-against-a-rule-written-first) | More agent techniques are tried, each against a rule written first | Verifier, workers and critic kept; planning dropped |
| [D-037](#d-037-the-setup-is-frozen-and-the-analyst-test-split-is-run-once) | The setup is frozen, and the analyst test split is run once | 0.995 against 0.934 for the pipeline |
| [D-038](#d-038-the-finance-agent-benchmarks-public-questions-an-outside-reference-with-edgar-wide-tools-and-a-rubric-grader) | The Finance Agent Benchmark's public questions: an outside reference, with EDGAR-wide tools and a rubric grader | 47.2 of 100 |
| [D-039](#d-039-the-product-surface-an-api-over-the-frozen-agent-served-from-the-cache) | The product surface: an API over the frozen agent, served from the cache | 188 of 196 answers replay |
| [D-040](#d-040-load-test-of-the-replay-service-and-what-scaling-would-change) | Load test of the replay service, and what scaling would change | One process per container; 4 workers failed |
| [D-041](#d-041-a-facts-look-up-that-times-out-in-the-verifier-leaves-the-figure-unconfirmed) | A facts look-up that times out in the verifier leaves the figure unconfirmed | Done |
| [D-042](#d-042-a-replay-bundle-so-anyone-can-run-the-demo-without-the-authors-data) | A replay bundle, so anyone can run the demo without the author's data | 181 MB, checked by hash |
| [D-043](#d-043-decline-precision-how-often-a-decline-is-right-by-the-status-the-api-shows-and-by-the-judge) | Decline precision: how often a decline is right, by the status the API shows and by the judge | Flag set on 1 of 9 declines |
| [D-044](#d-044-the-analyst-sets-numeric-gold-is-a-row-the-agents-own-tool-serves) | The analyst set's numeric gold is a row the agent's own tool serves | Limits what D-037 can show |
| [D-045](#d-045-a-declined-status-read-from-the-answers-first-sentence-tried-not-kept) | A "declined" status read from the answer's first sentence: tried, not kept | Rejected by its rule |
| [D-046](#d-046-how-often-the-figure-check-confirms-by-chance-and-figures-too-round-to-check) | How often the figure check confirms by chance, and figures too round to check | Round figures reported apart |
| [D-047](#d-047-the-exact-numeric-scorer-misread-full-dollar-amounts-and-stated-decreases) | The exact numeric scorer misread full dollar amounts and stated decreases | Exact score 0.90 to 0.95; no decision moved |
| [D-048](#d-048-what-the-verifier-and-the-critic-guarantee-measured-on-the-test-run) | What the verifier and the critic guarantee, measured on the test run | 40 of 196 answers keep an unconfirmed amount |
| [D-049](#d-049-exact-intervals-for-accuracy-near-100) | Exact intervals for accuracy near 100% | Final agent 0.972 to 1.000 |
| [D-050](#d-050-a-table-look-up-for-structured-comparisons-and-what-the-agent-adds-to-it) | A table look-up for structured comparisons, and what the agent adds to it | A plain query answers 26 of 26 |
| [D-051](#d-051-is-the-gain-the-agent-or-the-context) | Is the gain the agent, or the context? | Mostly the context: 57 of 60 against 59 |
| [D-052](#d-052-a-cited-xbrl-fact-is-shown-with-its-stored-value-period-and-filing) | A cited XBRL fact is shown with its stored value, period and filing | Done |
| [D-053](#d-053-the-public-demo-one-container-replay-only) | The public demo: one container, replay only | Done |

---

## D-001 Rebuild v1 instead of patching it

**Decision.** Tag v1 as `v1-prototype` and rebuild a small system from scratch. The few useful v1 pieces get ported deliberately.

**Why.** v1's benchmark was invalid, and its components had never been measured (see [V1_POSTMORTEM.md](V1_POSTMORTEM.md)). Patching would have kept about 23k lines whose value was unknown.

**Alternatives.** Fix the bugs in place, which leaves unmeasured complexity behind. Start a new repository, which loses the history and the postmortem.

---

## D-002 Call Gemini through the google-genai SDK directly

**Decision.** Use one thin wrapper (`filing_analyst/llm.py`) over Google's `google-genai` SDK on Vertex AI.

**Why.** The project uses a single provider, so a multi-provider layer such as LiteLLM adds a large dependency and no benefit. The SDK reports token usage directly, including thinking tokens, which matters for cost accounting.

**Revisit if** a second provider is needed, for example a judge from a different model family.

---

## D-003 Exact-match response cache; no semantic cache

**Decision.** Cache a model response only under a hash of the exact request (model, parameters, full input) plus a run namespace.

**Why.** In v1, a similarity-based cache returned answers for questions that differed in company or year, and it contaminated the ablations. An exact cache makes reruns free and deterministic without ever returning an answer to a different question. Different repeats of one configuration use different namespaces, so run-to-run variance can be measured rather than hidden. No separate repeat run has been made (D-030): each arm run regenerates the questions its arm doesn't touch, and flips on those measure the noise (D-026).

**Revisit if** serving cost ever needs a semantic cache. That cache's key would have to include filters, corpus version and user, and it would need its own tests.

---

## D-004 uv for packaging; audit the lock file, not the environment

**Decision.** Use uv with `uv.lock`. CI audits the pinned, hashed versions exported from the lock. Pre-commit runs only fast local checks. Type checks, tests and the audit run in CI.

**Why.** Poetry seeded every virtualenv with its own `pip`, and an environment-wide audit then failed on a package the project doesn't depend on. Auditing the lock checks exactly what the project declares. uv also resolves in seconds.

---

## D-005 FinanceBench open sample is the headline benchmark, with the paper's full filing set

**Decision.** Evaluate on the 150 public FinanceBench questions. Report the paper's settings, including the shared index over every filing in the official document list, not just the 84 filings the questions refer to.

**Why.** The questions and answers were written by finance experts, each with an evidence page, and published results exist to compare against. Keeping the unused filings as distractors matches the paper. An 84-filing index would make retrieval easier and the comparison misleading.

**Corpus details (checked 2026-11-28).**
- The document-information file lists 360 unique filings (one row is duplicated), matching the paper's 360.
- The upstream `pdfs/` folder holds 8 more PDFs with no metadata. These are excluded.
- Two listed filings (Intel 8-Ks dated 2023-02-10 and 2023-08-16) cannot be parsed by PDFium. Neither is referenced by any question.
- The shared index therefore covers **358 filings** (53,180 pages, about 27M words; [`corpus_stats.json`](../evals/results/corpus_stats.json)), and every filing a question needs is included.

**Limits.** n=150 gives roughly ±8 percentage points of 95% confidence interval on accuracy, so paired tests are needed to compare configurations. The data is CC-BY-NC-4.0 (per its Hugging Face release) and the source filings are not redistributed here. **Corrected 2026-12-22:** this entry said the data itself was not redistributed, which was wrong. The saved answer files under `evals/results` repeat FinanceBench's questions and gold answers. The README now gives the attribution and the non-commercial licence those files fall under.

---

## D-006 Gold answers come from an authoritative source or a human check, never only from a model

**Decision.** The small evaluation set over the NVDA/WMT/NFLX/UNH filings takes numeric answers from SEC's XBRL `companyfacts` API. A model may draft narrative and unanswerable questions, but each item is kept only after a person checks it against the filing, and the check is recorded.

**Why.** v1's golden set was generated by a model and never reviewed. When a model writes the answers that grade a model, errors in the labels are invisible.

**Update (D-024).** No person checks the narrative items after all. They are machine-verified instead: mechanical checks against the filing text plus a review by a third model. They are reported as such, never as human-verified.

---

## D-007 PDF text extraction with pypdfium2

**Decision.** Extract text page by page with `pypdfium2` (PDFium), keeping page boundaries.

**Alternatives.**
- PyMuPDF: fast and table-aware, but AGPL-licensed, which is a real constraint for a product.
- pdfplumber: good table geometry, but slow at about 53k pages.
- pypdf: slower, with weaker layout handling.
- Vision models or layout-aware parsers: possibly better on tables, but cost and latency are much higher.

**Validated (2026-11-28).** `python -m filing_analyst.evals.check_financebench_pages` ([`page_check.json`](../evals/results/financebench/page_check.json)) compares each of the 189 evidence snippets with every extracted page of its filing:
- All 189 match best on the labelled page, so FinanceBench page numbers are **0-based** and line up with our page indices.
- 8 of them have word overlap below 80% even on the correct page. FinanceBench's own snippet text is missing spaces ("cashandcashequivalents"), so the gap is in the gold text, not our extraction.

Error analysis will show whether table extraction is a significant failure source. If it is, a table-aware parser gets tested as an ablation.

---

## D-008 Exact vector search in memory; no vector database yet

**Decision.** Store normalized embeddings in a numpy array and score every chunk with one matrix product. Filters are boolean masks.

**Why.** The FinanceBench index has 135,542 chunks × 768 dimensions (about 416 MB as float32). An exact search over all of it takes milliseconds on a CPU. Approximate (ANN) indexes such as HNSW trade recall for speed, which is the wrong trade when the goal is to measure retrieval quality, and a vector database adds a service to run.

**Revisit when** the corpus grows past roughly 10^6–10^7 chunks, or when serving needs concurrent writes or replication. At that point, use Qdrant or pgvector with HNSW, and measure ANN recall against this exact search.

---

## D-009 Fixed dev/test split of FinanceBench

**Decision.** Split the 150 questions deterministically by a hash of each question ID, stratified by question type. That gives 51 dev questions (17 per type) and 99 test questions. Tuning (chunk size, k, fusion weights, prompts) uses dev only, and reported numbers use test only.

**Why.** Choosing settings on the questions you report on overstates performance. The cost is a smaller test set, with a 95% CI of roughly ±10 percentage points on accuracy near 50% (about ±6 near 90%), so configuration comparisons use paired tests on the same questions.

---

## D-010 Evaluation protocol

**Ablation types.**
- *Parameter sweeps* for knobs (chunk size, k, weights). These run on retrieval-only metrics, which cost no LLM calls.
- *Leave-one-out* from the final system, to attribute each component's contribution.
- *Incremental waterfall* in pipeline order, to show the path from baseline to final. Contributions depend on order, which is stated alongside.
- *Add-one* to a bare baseline, for baselines only.
- *Small factorials* when two components may interact.

**Keep rule, fixed before running.** A component stays only if the paired-bootstrap 95% CI of its effect on the primary metric excludes zero, or if it ties and is cheaper. Rejected components are reported as rows, with their numbers.

**Records.** Each run writes its config, per-question results, summary with CIs, git commit and estimated cost under `evals/results/`. Cheap rejected options stay as tested config switches. Expensive ones are removed after their results are frozen, and stay reproducible from the recorded commit.

**Self-checks.** A run fails instead of reporting if any question gets no results or if the index lacks a needed filing. Each result records which components actually executed.

**Fair chunk comparison.** Retrieval quality is reported both at k chunks and within a fixed word budget. Larger chunks cover more text per slot, so at equal k they look better for a reason that costs the generator context space.

**Tests.** The project's own code runs for real in tests. Replacements are kept to I/O boundaries: the model client, index loading and file locations. A few tests patch a module function that does I/O (`pipeline.get_index`, `store.load_corpus`) rather than inject it; that is recorded here instead of refactored. Every committed answer summary is recomputed from its committed rows in CI (`tests/test_committed_results.py`).

---

## D-011 Chunk size: 256 words, chunks bounded by pages

**Decision.** Split each page into chunks of at most 256 words (median 240, about 330 tokens), keeping table rows whole, with no overlap.

**Evidence.** Dev split, single-filing setting, dense retrieval, 51 questions (`evals/results/retrieval/fb_dev_chunking/`):

| Chunks | hit@1 | MRR@20 | Hit within 1,000 words | Hit within 2,000 words |
|---|---|---|---|---|
| Whole page (median 513 words) | 0.49 | 0.67 | 0.63 | 0.80 |
| 512 words | 0.47 | 0.64 | 0.65 | 0.90 |
| **256 words** | **0.57** | **0.73** | 0.90 | **0.92** |
| 128 words | 0.47 | 0.65 | **0.92** | **0.92** |

Paired bootstrap differences (256 minus the alternative, 95% CI):
- vs whole page: +0.275 [+0.157, +0.392] within 1,000 words
- vs 512: +0.255 [+0.137, +0.373] within 1,000 words
- vs 128: −0.020 [−0.059, 0.000] within 1,000 words, but +0.077 [+0.022, +0.136] MRR, with half as many chunks

**Why words rather than tokens.** Word counts are tokenizer-independent and easy to inspect. In these filings, one word is about 1.3–1.5 Gemini tokens.

**Under the evidence-level metric (D-014):** 256 vs whole page is +0.049 [−0.027, +0.123] in evidence MRR (a tie) and +0.078 [+0.020, +0.157] in evidence hit within 2,000 words, so the choice holds.

**Not yet tested.** Overlap.

---

## D-012 BM25 and hybrid search: rejected

**Decision.** Use dense retrieval alone, both when the filing is known and in the shared 358-filing index. The finance analyzer stays as the BM25 analyzer, in case BM25 is revisited.

**Evidence.** Dev split, 256-word chunks (`evals/results/retrieval/fb_dev_bm25/`):

| Setup | hit@1 | hit@5 | MRR@20 | Hit within 2,000 words |
|---|---|---|---|---|
| Dense | **0.57** | **0.92** | **0.73** | 0.92 |
| BM25, basic analyzer | 0.10 | 0.29 | 0.19 | 0.33 |
| BM25, finance analyzer | 0.16 | 0.47 | 0.28 | 0.51 |
| Hybrid RRF, BM25 weight 1.0 | 0.25 | 0.67 | 0.46 | 0.78 |
| Hybrid RRF, BM25 weight 0.25 | 0.45 | 0.92 | 0.62 | **0.94** |

- The finance analyzer improves BM25: hit@5 +0.176 [+0.059, +0.294].
- Even the best hybrid is worse than dense on ranking: MRR −0.102 [−0.174, −0.041]. Its gain within 2,000 words (+0.020 [0.000, +0.059]) is within noise.

**Why BM25 is weak here.**
- **Vocabulary mismatch.** Metric questions use standard names ("capital expenditure"), while statements use line-item labels ("Purchases of property, plant and equipment").
- **Shared vocabulary within a filing.** Once the filing is fixed, every page shares the company's terms, so exact matching has little left to discriminate.

**Shared setting** (all 358 filings, no filter; `evals/results/retrieval/fb_dev_shared/`):
- Dense: hit@5 0.80, MRR 0.59, right filing in the top 5 for 0.92 of questions.
- BM25 alone: hit@5 0.10, and only 0.35 found the right filing in its top 5.
- The best hybrid (BM25 weight 0.25) is still worse than dense on ranking: MRR −0.119 [−0.209, −0.031]. Its gain at finding the right filing, +0.020 [0.000, +0.059], is within noise.

So exact company and year terms didn't make BM25 useful for picking the filing either.

**Outside evidence (added 2026-12-22).** An independent study on the same 150 questions found the same order: dense, then hybrid, then BM25 ([arXiv 2602.17981](https://arxiv.org/abs/2602.17981)). A larger benchmark whose queries were rewritten to carry the company and year found BM25 ahead ([arXiv 2604.01733](https://arxiv.org/abs/2604.01733)). So this result is specific to questions phrased like FinanceBench's.

**What the shared setting does show.** Dense loses hit@5 −0.118 [−0.216, −0.039] and MRR −0.134 [−0.210, −0.070] compared with knowing the filing. The next experiment routes each question to its likely filings (company, fiscal period, form type) before searching.

---

## D-013 Route questions to filings by company and fiscal year

**Decision.** In the shared index, search only the filings of the companies a question names, from the latest fiscal year mentioned or the year after. The rules live in `retrieve/route.py`: official names, filing-name forms, standard tickers and short names, and year forms such as FY2018, FY22 and "fiscal 2022". If no company is found, search everything. If a step finds nothing, keep the wider set.

**Evidence.** Dev split, dense, 256-word chunks (`evals/results/retrieval/fb_dev_routing/`):

| Routing | Strict hit@5 | Evidence hit@5 | Evidence MRR@20 | Filings searched (mean) | Right filing kept |
|---|---|---|---|---|---|
| None | 0.80 | 0.86 | 0.68 | 358 | 1.00 |
| Company | 0.80 | 0.86 | 0.68 | 9.0 | 1.00 |
| **Company + year** | **0.82** | **0.88** | **0.70** | **3.3** | 0.98 |
| Company + year + quarter | 0.82 | 0.88 | 0.70 | 3.1 | 0.98 |
| *Filing known (ceiling)* | *0.92* | *0.92* | *0.76* | *1* | *1.00* |

- Company + year vs none: evidence MRR +0.023 [+0.005, +0.050] and strict MRR +0.036 [+0.008, +0.076]. The guardrail (evidence hit within 2,000 words) is unchanged.
- Company + year vs the known-filing ceiling: evidence MRR −0.054 [−0.128, +0.009], no longer significantly different.
- Routing by company alone changes nothing; dense retrieval already finds the right company.
- The one routing miss: a Pfizer question about 2019 whose gold evidence is in the FY2021 10-K. The year window was not widened to catch it, since changing a rule for one dev question would be fitting the dev set.

**Not tried: LLM-based routing.** The rules already keep the right filing for 50 of 51 dev questions, so a model could fix at most one, at the cost of an API call and latency per query. Revisit if end-to-end error analysis shows routing errors.

---

## D-014 Evidence-level retrieval metrics; primary metric fixed

**Problem.** In the shared index, five dev questions that the known-filing search answered were "lost". Reading them showed the search had found the same evidence in a different filing:
- AMD's annual report contains its 10-K word for word.
- Ulta's 10-K repeats the income statement in its Q4 earnings release.
- Two questions without a year were answerable from several years' filings.

Strict page matching counts these as misses.

**Decision.**
- Report each retrieval metric twice. *Strict*: the exact gold page, comparable to other work. *Evidence-level*: any retrieved page containing at least 80% of the gold evidence snippet's distinct tokens (`evals/evidence.py`). Snippets with fewer than 15 distinct tokens fall back to the strict page.
- From here on, the **primary retrieval metric is evidence-level MRR@20**, and **evidence-level hit within 2,000 words is a guardrail** that a change must not lower.

**Honesty note.** D-010's keep rule referred to "the primary metric" without naming one, and this choice was made after the chunk-size, BM25 and routing experiments. Every earlier decision was rechecked under the new primary metric and none flips. For example, 256 vs 128-word chunks is +0.072 [+0.018, +0.131], and hybrid vs dense is −0.114 [−0.190, −0.051] with the filing known and −0.123 [−0.192, −0.054] across all 358.

---

## D-015 Reranker candidates: local open cross-encoders first

**Decision.** The first reranking experiment compares two open cross-encoders that run locally on CPU through FlashRank (ONNX):
- `ms-marco-TinyBERT-L-2-v2` (2 layers, 3.4 MB)
- `ms-marco-MiniLM-L-12-v2` (12 layers, 22.7 MB)

Each reranks the top dense candidates after routing, on the dev split. Per the keep rule (D-010), a reranker stays only if it raises evidence MRR@20 significantly without lowering the guardrail. Between two that tie, the cheaper (faster) one wins.

**Why these first.**
- *No per-query cost and no new cloud service.* After a one-time model download, reranking costs only CPU time, so the trade-off to measure is latency, which the runner records per question.
- *Reproducible by anyone.* No credentials or paid API are needed to rerun this stage, unlike the embedding stage.
- *A clear baseline.* These models were trained on MS MARCO web search, not financial filings. Whether a small general-domain cross-encoder helps on 10-K text is itself a useful answer: if it doesn't, a domain-tuned or larger reranker has to beat a measured baseline rather than an assumption.
- *Two sizes* show whether reranking quality scales with model size at this task's latency budget.

**Considered and deferred.**
- **Vertex AI Ranking API** (Google's hosted cross-encoder). This is the likely production choice on GCP: fast, about $1 per 1,000 queries, and trained more broadly. It needs the Discovery Engine API enabled on the project and adds a per-query dependency on a managed service. Revisit if the local models don't help, or as a build-vs-buy comparison.
- **Gemini as a listwise reranker** (one LLM call orders all candidates). It is potentially the strongest on reasoning-heavy questions, but it adds a ~16k-token call and seconds of latency to every query, and its output can vary between runs. Revisit if error analysis shows ranking failures that need reasoning.
- **Larger open rerankers** (for example bge-reranker-v2-m3, about 568M parameters). These need PyTorch and are much slower on CPU. Revisit if MiniLM helps and the trend suggests size matters.

**Result: both rejected.** Dev split, shared index with company + year routing (`evals/results/retrieval/fb_dev_rerank/`):

| Reranker | Evidence hit@5 | Evidence MRR@20 | Evidence hit within 2,000 words | Rerank time per question (CPU) |
|---|---|---|---|---|
| **None** | **0.88** | **0.70** | **0.88** | 0 |
| TinyBERT, top 50 | 0.55 | 0.33 | 0.65 | 0.6 s |
| MiniLM, top 20 | 0.65 | 0.42 | 0.80 | 4.8 s |
| MiniLM, top 50 | 0.53 | 0.34 | 0.67 | 14.0 s |

Paired differences in evidence MRR against no reranker:
- TinyBERT top 50: −0.368 [−0.468, −0.264]
- MiniLM top 20: −0.286 [−0.395, −0.176]
- MiniLM top 50: −0.363 [−0.469, −0.260]

**Why it fails (checked, not assumed).**
- **Not a bug.** FlashRank's output is sorted by descending score, as the code assumes.
- **A systematic domain shift.** On questions where dense search ranked the evidence first, MiniLM pushed financial-statement tables down and promoted prose that repeats the question's words. For "FY2018 capital expenditure for 3M", dense ranked the Consolidated Statement of Cash Flows first. MiniLM ranked a paragraph about "investments in property, plant and equipment" first instead.
- **Tables suffer most.** Evidence MRR on metric questions, which tables answer, fell from 0.84 to 0.39. On domain questions it fell from 0.74 to 0.47.
- **More candidates make it worse.** Reranking 50 is worse than reranking 20, because there is more prose to promote.

These models were trained on MS MARCO web passages, which answer in sentences, not tables.

**Revisit condition.** Any reranker considered later (Vertex Ranking API, a Gemini listwise reranker, a larger or finance-tuned model) must first show it does not demote statement tables. Metric-question MRR against the no-reranker baseline is the specific check.

---

## D-016 Final retrieval setup and its one-time test-split result

**Setup** (chosen on dev only): dense retrieval with `gemini-embedding-001` (768 dimensions) over 256-word page-bounded chunks, company + fiscal-year routing, no BM25, no reranker.

**Test split, run once** (99 questions never used for any decision; `evals/results/retrieval/fb_test_*`):

| Setting | Evidence hit@5 | Evidence MRR@20 | Strict hit@5 | Strict MRR@20 | Evidence hit within 2,000 words |
|---|---|---|---|---|---|
| Filing known (ceiling) | 0.97 | 0.69 | 0.96 | 0.67 | 0.98 |
| **All 358 filings, routed** | **0.92** [0.86, 0.97] | **0.63** [0.56, 0.70] | **0.88** | **0.59** | **0.94** |
| All 358 filings, no routing | 0.90 | 0.61 | 0.84 | 0.56 | 0.94 |

- **Routing's gain replicates on test.** Evidence MRR +0.025 [+0.007, +0.049], against +0.023 on dev.
- **A gap to the ceiling remains.** Evidence MRR −0.060 [−0.098, −0.028]. On dev this gap was not significant; with nearly twice the questions, the test set can see it.

**Error analysis (test, after the run; nothing changed as a result).**
- **3 of 99 questions name no company** (Best Buy, Foot Locker and Ulta questions that assume the filing is given). The router correctly searches all 358 filings for these. That raises the mean number of filings searched to 14; the median stays small.
- **1 question was routed away from its evidence:** "Is growth in JnJ's adjusted EPS expected to accelerate in FY2023?" The gold page is in the FY2022 Q4 earnings release, because guidance for a year is published in the previous year's filings. The year window (stated year to year + 1) misses forward-looking questions.

A fix would add the prior year when the question is forward-looking ("expected", "guidance", "outlook"). It is **not** applied, because changing the router after seeing test results would invalidate the test set. Candidate fixes will be validated on the EDGAR question set instead (machine-verified, D-024).

**Answer run (2026-12-01).** The test split's one answer run, with the same retrieval setup plus abbreviation expansion, is in D-030: 0.91 [0.85, 0.96] correct at 4,000 words, the same as the oracle.

---

## D-017 No further reranker experiments before generation

**Decision.** Don't test Gemini listwise reranking or larger open rerankers now. Move on to answer generation, and let its error analysis decide whether reranking returns.

**Why.** The generator needs the evidence *in its context*, not at rank 1. On the test split, the final retrieval setup includes the evidence for:
- 44% of questions with the top chunk only
- 92% with the top 5 chunks
- 94% within 2,000 words
- **96% within 4,000 words** (about 5–6k tokens, which Gemini reads cheaply)

So with a 4,000-word context, a reranker can add at most about 4 points, and it must not disturb the 96% already covered, which the open cross-encoders failed to do (D-015). The candidates also have costs:
- Gemini listwise reranking adds a ~16k-token call and seconds of latency to every query.
- Large open rerankers need PyTorch and are slow on CPU, and like the MS MARCO models they were trained mostly on prose.

**Revisit when** generation error analysis attributes a meaningful share of wrong answers to evidence outside the context, or when a smaller context is needed for latency or cost. Gemini listwise would be tried first, gated on not lowering metric-question MRR (D-015). Context size (2,000 vs 4,000 words) is tested directly as a generation ablation.

---

## D-018 Answer generation and the LLM judge

**Generation.**
- **Model:** `gemini-3.8-flash` at temperature 0.
- **Context:** retrieved chunks in rank order up to a word budget, each labelled with company, filing and page.
- **Output:** structured JSON (the answer, the excerpt numbers relied on, and whether the excerpts were enough). Citations map back to pages, and the model is told to decline rather than guess.

**Judge.** `gemini-4-argon` grades each answer correct / incorrect / declined against FinanceBench's gold answer and justification, following the paper's labels. Unparseable judge output raises an error. (v1 silently scored it 0.5.)

**Rubric change found by reading outputs (judge-v1 → v2).** v1 accepted numbers "within 1% relative difference". It graded a closed-book "65.2%" correct against a gold "65.4%" for a question asking for one decimal place, and the model's working showed misremembered inputs. v2 requires ratios and percentages given to a stated precision to agree within one unit of the last decimal. Monetary amounts keep a 1% tolerance.

**Dev results, 51 questions** (`evals/results/answers/fb_dev_answers/`):

| Setting | Correct | Declined | Evidence in context |
|---|---|---|---|
| Closed-book (no documents) | 0.59 | 0.20 | n/a |
| Oracle (gold evidence pages) | 0.94 | 0.02 | 1.00 |
| Retrieval, 2,000 words | 0.88 | 0.06 | 0.88 |
| Retrieval, 4,000 words | 0.92 | 0.04 | 0.92 |

The judge is validated by cross-model agreement (κ = 0.94, D-019) and by exact numeric scores on the EDGAR set, where it agrees on 96 of 96 answers (D-024). Three gold answers are disputed (D-019, D-029); raw accuracy is the headline.

**Closed-book is high (0.59).** Closed-book answers quote exact figures (for example General Mills FY2020 free cash flow of $3,215.2M). Either the model knows widely published financials, or FinanceBench (public since late 2023) is in its training data. FinanceBench alone can't separate the two.
- **Control:** the EDGAR set (D-021) uses fiscal 2023–26 filings, filed January 2024 to March 2026. These are likely newer than the generator's training data, but its cutoff isn't published, so results will be split by filing date rather than assumed. If closed-book falls on the newest filings while retrieval holds, retrieval's value is not an artifact of contamination.
- **A related limitation:** closed-book answers reflect the model's present knowledge, while gold answers reflect the filing's date. For "does 3M maintain a stable dividend?", the model cited a 2024 cut against a gold answer written from the 2023 filing.

**Provenance.** Access to Vertex AI was cut off before this run finished, but every answer was already cached. The results were rebuilt with `--offline`, which serves only cached responses. One of 204 answers had no cached verdict and is reported as unjudged.

**Cost check.** Billing shows about $13 spent on everything so far, including embedding all 358 filings. The runner's deliberately high estimate was about $17.

---

## D-019 Judge validation, round 1: cross-model agreement; gold disputes logged

**What was measured.** 52 dev answers, sampled blind and stratified by judge verdict (19 correct, 17 incorrect, 16 declined), were labelled by `gemini-4-neon` (high reasoning). The author read every label and note for obvious errors, without relabelling. **These are not independent human labels**, and the result is recorded as cross-model agreement (`evals/results/judge_validation/summary.json`, field `labeler`).

**Result.**
- Cohen's κ = 0.94 over three classes (0.92 for correct vs not).
- Agreement is 0.96 in the sample and 0.95 reweighted to the full verdict mix (169 / 18 / 16).
- The two raters agreed on 94% of the judge's "incorrect" verdicts, 100% of its "declined" and 95% of its "correct".
- **The two disagreements are borderline, one in each direction:**
  - Closed-book Pfizer PP&E: the yes/no conclusion is right but the supporting figures are wrong. The judge said incorrect, the labels said correct. The rubric's "reasoning must not contradict the gold answer" supports the judge.
  - Oracle Boeing legal proceedings: the answer omits a materiality carve-out. The judge said correct, the labels said incorrect.
- No rubric change: there is no systematic direction to correct.

**What this does and doesn't show.**
- It shows the judge is consistent with a second strong model on clear and borderline cases alike.
- It does *not* rule out errors shared by both models. Both are Gemini, and models from the same family tend to share biases.
- ~~Independent validation comes next: about 30 test-split answers labelled by hand and blind.~~ Dropped (D-024). Instead the judge is checked automatically against exact numeric scores on every EDGAR numeric answer: 96 of 96 agree (D-024).

**Gold disputes** (`evals/gold_disputes.csv`), found from the labelling notes. Each quotes the filing text that contradicts the gold, and a test checks every quote is on its listed page. A third, Boeing 00585, came later from the gold check (D-029):
- `financebench_id_00283` (Pfizer, Upjohn separation cost). The filing says about $700M total, of which about 90% has been incurred, so about **$70M** remains. The gold's 77.78 (700/9) is an arithmetic error.
- `financebench_id_00080` (PayPal working capital). The gold's $1.6B uses a non-standard definition that excludes cash and investments. The standard measure is $57,517M − $45,101M = **$12,416M**, and the yes/no conclusion is unchanged.

Results are reported **raw** (FinanceBench as published) and **adjusted** (affected answers re-judged against the corrected gold, `python -m filing_analyst.evals.adjusted`).

**Result (2026-12-01):**
- **Dev** ([`fb_dev_answers.json`](../evals/results/adjusted/fb_dev_answers.json)):
  - retrieval at 4,000 words goes from 0.92 raw to 0.96 adjusted, as 00080 and 00283 turn correct;
  - the oracle goes from 0.94 to 0.98;
  - 2,000 words goes from 0.88 to 0.90;
  - closed-book is unchanged.
- **Test:** unchanged, since no dispute is a test question ([`fb_test_answers.json`](../evals/results/adjusted/fb_test_answers.json)).

---

## D-020 Reported figures from SEC companyfacts, with the fiscal-year trap handled

**Decision.** Numeric gold answers for the NVDA / WMT / NFLX / UNH question set, and any numeric-lookup tool, come from SEC's XBRL `companyfacts` API (`facts/companyfacts.py`), not from parsing filings.

**How values are selected.**
- **Fiscal year = the calendar year the period ends in.** That matches all four companies' labels; NVIDIA's and Walmart's years end in late January.
- **Flow items** (revenue, net income) keep only periods of 330–400 days, which excludes quarters and year-to-date figures.
- **Among annual filings, the most recently filed value wins,** to pick up restatements.

**Check** (`python -m filing_analyst.evals.check_companyfacts`, output in [`evals/results/companyfacts/check.json`](../evals/results/companyfacts/check.json); no network calls).
- **Independent source.** Netflix and Walmart 10-Ks are among the FinanceBench PDFs. Each income statement prints revenue for its own fiscal year and the two before.
  - **17 filings** are checked: 8 Netflix 10-Ks (2015–2022, figures in thousands) and 9 Walmart 10-Ks (2015–2023, in millions).
  - That gives **51 (filing, fiscal year) checks**, covering **21 distinct annual revenue figures**: Netflix FY2013–2022 and Walmart FY2013–2023. Most years are checked in more than one filing.
  - All 51 checks find the companyfacts figure printed in the PDF text.
  - Every match is the latest-filed value.
- **Not independently checked.** The newest years (Netflix and Walmart after FY2022/23, and all of NVIDIA and UnitedHealth) have no filing PDFs in the repo.
  - They come from the same selection logic, and `check.json` records the 10-K accession number behind each one, so they can be looked up.
  - Examples: NVDA FY2025 $130,497M, UNH FY2023 $371,622M, NFLX FY2023 $33,723M, WMT FY2025 $680,985M.

**Root cause of v1's wrong figures** (from v1's code and `data/financial_facts.json` at the `v1-prototype` tag; the same check reproduces it).
- v1's parser took every inline-XBRL number in a 10-K's HTML. It ignored each number's context, which holds its period and any segment, and labelled all of them with the fiscal year of the *filing*.
- When deduplicating by (company, concept, year), the last number in the document won. That is usually the oldest comparative column, or a segment or percentage figure.
- Of v1's 27 revenue and net-income facts:
  - **17** are real consolidated totals from **two years earlier**. For example, NVIDIA's "FY2024 / FY2025 / FY2026" revenues ($26,914M, $26,974M, $60,922M) are the real FY2022 / FY2023 / FY2024 figures, and UnitedHealth's "FY2025 net income $22,381M" is FY2023.
  - **10** are not consolidated annual totals at all: Netflix "revenue" of 12.1 is a percentage, and UnitedHealth "revenue" of $494M is a single line item.
  - **None** is right.
- companyfacts exposes the same trap in its `fy` field: a FY2024 10-K reports FY2023 and FY2022 too, all with fy=2024.
  - This module assigns years by each fact's own period end and keeps only annual periods. companyfacts itself holds only consolidated (non-segment) facts.
  - The tests in `tests/test_companyfacts.py` cover the fiscal-year trap, quarter and year-to-date filtering, restatements, and the v1 explanation.

---

## D-021 The EDGAR corpus and a numeric question set with gold from XBRL

**Corpus.** 12 10-Ks from NVIDIA, Walmart, Netflix and UnitedHealth, covering FY2023–26 (three per company). They are SEC's primary HTML documents, kept in `data/edgar/filings`.
- `python -m filing_analyst.datasets.edgar fetch UNH 2024` downloads a 10-K: the accession comes from companyfacts, the file name from SEC's submissions index, and the result is checked against companyfacts. Eleven files came from v1's downloads. UnitedHealth's FY2024 10-K, which v1 never fetched, came from this command.
- `datasets/edgar.py` ties each file to its SEC accession number, fiscal year and period end, using companyfacts. Every fact there carries the accession, form and filing date of the filing that reported it.
- Documents are named like FinanceBench's (`NVIDIA_2026_10K`), so the router, chunker, index and page-level metrics work unchanged.

**Parsing** (`ingest/html.py`).
- **Pages** are split at the filings' own page-break rules: 72–87 pages per 10-K. Answers cite pages exactly as on FinanceBench.
  - **Check:** on all 965 of the 989 pages that carry a printed page number, that number is the page index plus one fixed offset per filing. So no page break was missed or invented.
- **One block, one line.** In inline XBRL every paragraph is a `<div>`, so flattening the tree, as v1 did, runs paragraphs together.
- **Tables** come out one row per line. The `$`, `)` and `%` cells SEC tables split off are merged and empty spacer cells dropped. NVIDIA's income statement reads `Revenue | $215,938 | $130,497 | $60,922`.
- **Hidden content is dropped:** the `ix:header` XBRL metadata and anything styled `display:none`.
- **Standard-library parser only.** It tolerates malformed markup, never resolves external entities and adds no dependency.
- **Check:** in all 12 filings, that year's companyfacts revenue (as reported in the filing itself) appears in the parsed text, on 2–6 pages each.
- Both checks come from `python -m filing_analyst.datasets.edgar`, written to [`evals/results/edgar/corpus_check.json`](../evals/results/edgar/corpus_check.json).

**Numeric questions** (`datasets/edgar_questions.py` → [`evals/datasets/edgar_numeric.jsonl`](../evals/datasets/edgar_numeric.jsonl)): 32 questions with no model involved in writing or answering them.
- **Coverage.** For each company's latest 10-K: revenue, net income, diluted EPS, operating cash flow, revenue growth and operating margin. For the 10-K before it: revenue and net income.
- **Gold values come from the question's own filing**, matched by accession, never from a later restatement. After Netflix's and Walmart's stock splits, later 10-Ks restate EPS, but the filing in context shows the original figure.
- **Every input must be printed in that filing's parsed text.** The pages where it appears become the evidence pages, so retrieval on this set is scored like FinanceBench. No question was dropped.
- **Tolerances follow judge-v2:** money within 1%; percentages and per-share amounts within one unit of the stated decimal.

**Why this set.**
1. **A contamination control for closed-book.** The filings date from January 2024 to March 2026.
2. **Scoring that needs no judge.** Exact gold values allow automatic numeric scoring, which also checks the LLM judge on these answers for free.
3. **Routing within one company.** It tests period routing across a company's own years, where FinanceBench mostly has one filing per question.

**Gaps.**
- 10-Qs are on disk but not yet in the corpus.
- Narrative and unanswerable questions are still to come: model-drafted, and kept only after the author checks each against the filing (D-006). *Superseded by D-024: they are machine-verified instead.*
- ~~Nothing has run yet.~~ Ran 2026-12-01 (D-022, D-024).

---

## D-022 Running the EDGAR set: same runner, plus an exact numeric score

**Decision.** The EDGAR numeric set runs through the same answer runner, prompts, judge and metrics as FinanceBench. Only the corpus and the questions change: `dataset = "edgar_numeric"` in [`evals/configs/edgar_numeric_answers.toml`](../evals/configs/edgar_numeric_answers.toml) selects them.
- **Corpus.** Retrieval uses its own index over the 12 EDGAR 10-Ks (scope `edgar`), with the same chunking, embeddings and company + fiscal-year routing.
  - Unlike FinanceBench, which is pinned to one dataset commit, the EDGAR corpus grows. So its index directory name includes a hash of the sorted (document, accession) list: adding or refetching a filing builds a new index instead of silently reusing one that lacks it. The router learned the names "NVIDIA" / "NVDA" / "Nvidia" and "UnitedHealth Group" / "UNH" / "UnitedHealth".
- **Checks before any model call** (`python -m filing_analyst.evals.check_edgar_questions` → [`evals/results/edgar/questions_check.json`](../evals/results/edgar/questions_check.json)):
  - Routing keeps the question's own filing for 32 of 32 questions. 24 route to exactly one filing. The other 8, previous-year questions, also keep the next year's 10-K, which repeats the figures as comparatives.
  - Every gold input is printed in the oracle context for 32 of 32 questions (4.5 pages on average).

**Every answer gets two scores.**
1. The LLM judge, as on FinanceBench.
2. An exact numeric score against the XBRL value ([`evals/numeric.py`](../src/filing_analyst/evals/numeric.py)):
   - Only numbers carrying the question's unit count (`$` or a scale word for money, `%` for percentages), so years and page numbers are ignored.
   - Negatives are read only in accounting form (`(1,234)`, `$(1,234)`, `(11.8)%`) or from a minus sign touching the digits. A prose aside like "(11.8%)" stays positive.
   - The first such number is the answer, so an answer that lists both the right and the wrong year doesn't get credit.
   - Tolerances follow judge-v2.

**Why two scores.** Where the scorer finds a number, the summary reports how often the judge agrees with it on correct vs not correct. That checks the judge on every EDGAR answer, with no extra labelling.

**Unchanged results.** An offline re-run of the FinanceBench dev answers after these changes reproduces every committed answer and metric.

**Ran 2026-12-01.** Closed-book 5/32, oracle 32/32, retrieval 32/32; the judge agrees with the numeric score on 96 of 96 ([`DATA_AND_EVAL.md`](DATA_AND_EVAL.md)).

---

## D-023 Narrative, unanswerable and false-premise questions: drafted with quotes, kept only when verified

**Decision.** 18 candidates over the four latest EDGAR 10-Ks, in [`evals/datasets/edgar_narrative_candidates.csv`](../evals/datasets/edgar_narrative_candidates.csv):
- **13 narrative questions**, such as segments, headcount, customer concentration, growth drivers and the medical care ratio.
- **3 unanswerable questions**, which test whether the system declines instead of inventing an answer:
  - Netflix's 2025 paid memberships: the 2025 10-K no longer reports them. The 2024 10-K did, which the candidate notes for reference but leaves out of the gold answer.
  - NVIDIA's fiscal 2027 revenue: that year hadn't ended when the 10-K was filed.
  - UnitedHealth's 2026 guidance: the 10-K gives none.
- **2 false-premise questions**: Walmart's Brazil sales (Brazil isn't among its markets) and "why did NVIDIA's revenue decline" (it rose 65%).

**Grounded by construction.** The candidates are model-drafted from the filings' parsed text, not from memory.
- **Narrative:** each answer comes with one or more supporting quotes, copied verbatim from its evidence pages. Together they cover every fact in the answer: segment names, both years of a comparison, and so on.
- **Unanswerable:** each carries an `absent` pattern that must match nowhere in the filing.
- **The check** (`python -m filing_analyst.datasets.edgar_narrative` → [`evals/results/edgar/narrative_check.json`](../evals/results/edgar/narrative_check.json)) re-verifies both on every run. All 18 pass.

**Machine-verified (D-024).** Passing these checks shows the quotes exist, not that each answer is right or each question fair. That second step was first planned as an author check. It is now mechanical support checks plus a review by a third model (D-024). The runner (`dataset = "edgar_narrative"`, [`edgar_narrative_answers.toml`](../evals/configs/edgar_narrative_answers.toml)) uses only candidates that pass both.

**Scoring.**
- The LLM judge grades these, since there is no exact value.
- On unanswerable questions, a decline counts as correct; inventing an answer does not.
  - Each answer falls into exactly one outcome (correct, declined or incorrect), so the three rates add up to 1.
  - The summary also reports how many unanswerable questions were declined.
- False-premise questions are graded normally: the right answer corrects the premise from the filing.
- On FinanceBench nothing changes (an offline re-run reproduces every result).

---

## D-024 The narrative set is machine-verified, and human labels are dropped

**Decision.** No hand-labelled gold and no hand-verified questions. (The author still reads failures and disputes and writes up what they show; that is analysis, named as such, never a label the scores depend on.)
- The 18 narrative, unanswerable and false-premise candidates (D-023) enter the eval only if they pass **mechanical checks** and a **review by a third model**. They are reported as *machine-verified*, separately from FinanceBench.
- The planned hand labels for judge validation (D-019) are dropped. The judge will be checked against **exact numeric scores** instead, once the EDGAR numeric runs exist.

This supersedes the "a person checks it" part of D-006 for narrative items, and the verification steps of D-023.

**Why.**
- The author is an engineer, not a financial analyst.
- A hand check by someone who can't judge, say, whether an answer about the medical care ratio is complete would put a "human-verified" label on the data without the assurance behind it. That overstates more than it adds.
- It's better to make the gold check itself wherever possible, and to label honestly what can't be.

**What still holds from D-006:** no gold answer comes from a model alone.
- Numeric gold is SEC XBRL (D-021).
- Narrative gold is quoted verbatim from the filing and checked mechanically.
- The model review adds a second, independent check on top.

**Mechanical checks** (`python -m filing_analyst.datasets.edgar_narrative`, no model) → [`narrative_check.json`](../evals/results/edgar/narrative_check.json):
- Every quote is verbatim on one of its evidence pages.
- **Every number in the answer appears in its quotes or its question.** The same goes for every capitalized name (segments, products, places). This flagged one real gap: an answer naming NVIDIA's Rubin platform whose quote didn't. The quote was extended.
- For unanswerable questions, the `absent` pattern matches nowhere in the filing.
- All 18 candidates pass.

**Model review** (`python -m filing_analyst.evals.review_candidates`) → [`narrative_review.json`](../evals/results/edgar/narrative_review.json). *Ran 2026-12-01: 16 of 18 pass (003 and 006 fail; see DATA_AND_EVAL.md).*
- **Reviewer:** `review_model`, deliberately neither the generator nor the judge. It was `gemini-4-neon`, but on 2026-12-01 that model returned 403 for this cloud project, as did `gemini-4-carbon`. One-word probe calls found `gemini-4-hydrogen`, `gemini-3.1-pro-preview` and `gemini-2.5-pro` accessible. The reviewer is now `gemini-4-hydrogen`, the newest family that is still neither generator nor judge. No candidate had been reviewed before the switch.
- **Input:** only the filing text and the candidate.
- **Output:** strict yes/no fields. Is every fact supported? Is the answer complete? Is the question unambiguous? Does the text answer it?
- **Full filing for unanswerable questions,** since absence can't be judged from a few pages.
- **A candidate passes** only if every field its kind needs comes back right.

**Judge validation without hand labels.**
1. **Cross-model agreement:** κ = 0.94 on 52 dev answers (D-019).
2. **Exact numeric agreement:** every EDGAR numeric answer is scored against its XBRL value, and each run's summary reports how often the judge agrees on correct vs not correct (D-022). *Ran 2026-12-01: 96 of 96 agree, though no answer had a wrong number to catch.*

**Limits, stated rather than hidden.**
- The numeric check covers numeric questions only, so judge errors peculiar to narrative answers go unmeasured.

**Narrative results (2026-12-01).** Closed-book 4/16, oracle 15/16, retrieval 16/16 ([`edgar_narrative_answers`](../evals/results/answers/edgar_narrative_answers/)). Two limits showed up, both in answers with no filing in context:
- **The oracle is empty for 014 and 016.** An unanswerable question has no gold page, so its oracle run gets no excerpts and the generator falls back to the closed-book prompt (summaries count these rows as `no_context`). The oracle is a ceiling only for questions whose answer is on a page.
- **The judge labels a wrong-reason decline inconsistently.** Three near-identical "that period hasn't happened yet" answers were labelled correct, incorrect and declined. Retrieval answers never took that form, so the retrieval result stands, but it is a judge error peculiar to narrative answers, the kind the numeric check can't see.
- The reviewer, judge and generator are all Gemini models and may share blind spots.
- Narrative results are reported as machine-verified, alongside FinanceBench's expert-written gold rather than in place of it.

---

## D-025 What the dev error analysis changes

**Evidence.** Every miss in the three dev settings that have documents (oracle and both retrieval budgets) is tagged with a cause; closed-book's misses are not ([`docs/ERROR_ANALYSIS.md`](ERROR_ANALYSIS.md); `python -m filing_analyst.evals.error_analysis fb_dev_answers`). In the main setting (RAG, 4,000 words), the 5 non-correct answers out of 51 are:
- 2 disputed gold answers
- 1 retrieval miss on an abbreviation ("PPNE")
- 1 fiscal-year naming mismatch (Ulta)
- 1 unjudged

There are no arithmetic, reasoning or invented-number errors. Closed-book is wrong on 27% of the questions it answers; RAG at 4,000 words on 4%, and both of those are the disputed gold.

**Decisions.**
1. **Adjusted accuracy:** re-judge the disputed answers (now three, D-029) with corrected gold, and report raw and adjusted accuracy together (`evals/adjusted.py`; run queued in D-030).
2. **Two candidate arms, each kept only if it helps on dev and on the EDGAR set** (never tuned on test):
   - abbreviation expansion in the query (PPNE → PP&E, D&A, COGS, SG&A)
   - a generator note that a fiscal year may be named by the calendar year it ends in
3. **The 4,000-word budget stays.** The only misses specific to 2,000 words are a page that didn't fit and an ambiguity the larger context resolved.
4. **No generation change** until the test-split analysis shows a generation error.

**Caveat.** At n=51 these are individual cases, not rates. The test split gets the same analysis once, after its runs.

---

## D-026 Two candidate arms, with the keep rule fixed before they run

**The arms** (from D-025). Each is one run option on top of the main setting (RAG, 4,000 words).
- **Abbreviation expansion** (`expand_abbreviations`; [`retrieve/expand.py`](../src/filing_analyst/retrieve/expand.py)). The retrieval query gets each known finance abbreviation spelled out in parentheses: "PPNE" becomes "PPNE (property, plant and equipment)".
  - The list covers 25 terms of general finance vocabulary, in 30 spellings. Only PPNE came from the error analysis. Abbreviations with common other meanings (CFO, AR, COS) are left out.
  - Only the embedded query changes. Routing, reranking and the generator still see the question as asked.
- **Fiscal-year note** (`fiscal_year_note`). One extra instruction for the generator: a question's "FY2023" may be the company's own fiscal 2023 or the year ending in calendar 2023. Prefer the company's naming, and use the other reading only when the excerpts don't cover the first, saying so. The prompt version is recorded as `answer-v1+fy-note`.

**Which questions each arm touches,** counted offline before any run:
- **Abbreviation expansion** changes 8 of 51 dev queries (PPNE among them) and 17 of 99 test queries ([`corpus_stats.json`](../evals/results/corpus_stats.json)). It changes none of the EDGAR questions, because their templates spell every term out. So the EDGAR set can't test this arm, and for it D-025's "dev and EDGAR" becomes dev only. A retrieval-only check ([`fb_dev_abbrev_retrieval`](../evals/configs/fb_dev_abbrev_retrieval.toml)) needs only query embeddings.
- **The fiscal-year note** changes every prompt. On the EDGAR sets, it is a no-harm check: those questions use each company's own naming, and NVIDIA's fiscal year ends in January.

**The keep rule,** written before any arm ran and applied by `python -m filing_analyst.evals.compare`:
1. Pooled over every baseline/arm pair, the arm wins more of the questions it touched than it loses. A win is right only with the arm; a loss is right only without it.
2. It loses no EDGAR numeric question under the exact XBRL scorer, which needs no judge.

The tool also reports:
- flips on questions the arm didn't touch, which measure run-to-run noise;
- paired differences with bootstrap intervals and exact McNemar p-values. These are not the rule: with 8 touched dev questions, no test could reach significance.

An arm that passes joins the final configuration, and the test split then confirms it once, with no further changes.

**Why a rule, not a fix.** Patching exactly the two dev failures and calling them fixed would be tuning to dev. The rule asks each arm to net-win across all the questions it touches, and requires the note not to break EDGAR, where it could easily misread NVIDIA's years.

**Cost.**
- Two 51-question dev runs at about $1.2 each (generation plus judge, from committed estimates).
- One 32-question EDGAR numeric run and one 16-question narrative run.
- 51 query embeddings for the retrieval check.

**Result (2026-12-01).** Both arms ran against `fb_dev_answers/rag_w4000` ([`abbrev.json`](../evals/results/compare/abbrev.json), [`fy_note.json`](../evals/results/compare/fy_note.json)).

| Arm | Dev correct (paired) | Touched: wins / losses | Untouched flips | EDGAR | Rule | Decision |
|---|---|---|---|---|---|---|
| Abbreviation expansion | 0.92 → 0.94, diff +0.02 [−0.04, +0.08] | 8 touched: 1 / 0 (00302, the PPNE miss, declined → correct) | 43 untouched: 00080 won, 00585 lost | not touched | pass | **kept** |
| Fiscal-year note | 0.92 → 0.94, diff +0.02 [0.00, +0.06] | 51 touched: 1 / 0 (00080) | none (touches every prompt) | numeric 32/32, narrative 16/16, no losses | pass | **rejected** (override) |

- **Abbreviation expansion** fixed the question it was built for, and lost nothing it touched. Retrieval on dev moved the same way: hit@5 0.82 → 0.84, evidence hit@5 0.88 → 0.90, evidence hit@2000w 0.88 → 0.90 ([`fb_dev_abbrev_retrieval`](../evals/results/retrieval/fb_dev_abbrev_retrieval/)). It joins the frozen test configuration.
- **The untouched flips are the noise measure** (D-003). Two of 43 questions this arm never changed flipped, one each way, at temperature 0 with thinking on.
- **The fiscal-year note passed the rule and was rejected anyway.** The override is recorded here because it goes against a rule written in advance:
  - **Its one win is noise.** 00080 is the same question that flipped in the abbreviation run, where nothing touched it.
  - **It didn't fix its target.** Ulta 00606, the miss it was built for, was still declined.
  - **It caused cut-off replies.** Its first run had 2 of 51 answers stop at the output-token limit (00606, 01079). That run is kept as [`answers_run1_truncated.jsonl`](../evals/results/answers/fb_dev_arms/rag_w4000_fy_note/answers_run1_truncated.jsonl). The committed run is a clean re-run, since cut-off replies are never cached (D-030).
  - **What this shows about the rule.** An arm that changes every prompt "touches" every question. With one or two noise flips per run, it can pass on a single lucky flip. For an arm like that, the rule should require more wins than the untouched-flip rate predicts. That change applies from D-031 on, not retroactively.

**Update (2026-12-11): both reports rebuilt.** They were written while dev 00839 was still unjudged in the baseline run (D-018), so they paired 50 questions. It was judged later the same day (D-030, step 6), and the reports were not rebuilt. They are now, offline, with the commands below. 00839 is correct in all three runs, so it adds one question to the abbreviation arm's untouched set and one to the fiscal-year note's touched set. Wins, losses and both decisions are unchanged ([`abbrev.json`](../evals/results/compare/abbrev.json), [`fy_note.json`](../evals/results/compare/fy_note.json)).

How the runs were made:

```bash
python -m filing_analyst.evals.retrieval evals/configs/fb_dev_abbrev_retrieval.toml
python -m filing_analyst.evals.answers evals/configs/fb_dev_arms.toml
python -m filing_analyst.evals.answers evals/configs/edgar_numeric_arms.toml
python -m filing_analyst.evals.answers evals/configs/edgar_narrative_arms.toml
python -m filing_analyst.evals.compare abbrev fb_dev_answers/rag_w4000:fb_dev_arms/rag_w4000_abbrev
python -m filing_analyst.evals.compare fy_note fb_dev_answers/rag_w4000:fb_dev_arms/rag_w4000_fy_note \
    edgar_numeric_answers/rag_w4000:edgar_numeric_arms/rag_w4000_fy_note \
    edgar_narrative_answers/rag_w4000:edgar_narrative_arms/rag_w4000_fy_note
```

The EDGAR numeric arm run first lost 6 questions to a dropped network connection. They were written as `error` rows (D-030), and a re-run filled them from the cache and the API: 32/32.

---

## D-027 The API and UI run the evaluated pipeline, and prove it by replay

*Superseded by D-039 (2026-12-07): the API and pages run the frozen final agent instead. The `Pipeline` class described here was removed on 2026-12-11; the eval runner's retrieval setting still uses `Retriever` from `pipeline.py`.*

**What.**
- **[`pipeline.py`](../src/filing_analyst/pipeline.py)** holds the final configuration in one place:
  - routing by company and fiscal year (D-013)
  - dense search over 256-word chunks (D-011, D-012)
  - the top 50 chunks, trimmed to a 4,000-word budget (D-018)

  The eval runner's retrieval setting and the API both call it, and both answer with `generate/answer.py`.
- **[`api.py`](../src/filing_analyst/api.py)** (FastAPI):
  - `POST /ask` returns the answer, whether the filings support one, and each cited excerpt with its filing and 1-based page.
  - `GET /health` reports the loaded corpus.
- **[`ui.py`](../src/filing_analyst/ui.py)**: one Streamlit page that calls the API over HTTP.
- **`compose.yaml`**: the API and the UI from one image, with data mounted at run time.

**Choices.**
- **Stateless.** No sessions and nothing stored about callers, and the index is read-only. v1's session store had an IDOR (V1_POSTMORTEM). Any number of instances can serve behind a load balancer.
- **No vector database.** The index is an in-memory numpy matrix: 135,542 chunks × 768 floats, about 416 MB. Exact search takes about 30 ms per query here (D-008).
- **The API never builds an index.** Building one embeds the whole corpus, so a missing index fails at startup rather than starting a paid job.
- **Replay mode** (`FILING_ANALYST_API_OFFLINE`) answers only from the response cache, and an uncached question gets a 503. The demo runs with no cloud credentials, which keeps it working without a cloud account.
- **Localhost only.** There is no authentication, so compose binds both ports to 127.0.0.1. Question text is not logged, only lengths and timings.

**Update (2026-12-01).** Abbreviation expansion joined the final setup (D-026), so it is now `Pipeline`'s default, and the API runs it. The replay check and the compose stack's default namespace point at that run, `fb_dev_arms/rag_w4000_abbrev`. `python -m filing_analyst.evals.api_replay fb_dev_arms rag_w4000_abbrev` gives 51 of 51 identical ([`replay_fb_dev_arms_rag_w4000_abbrev.json`](../evals/results/api/replay_fb_dev_arms_rag_w4000_abbrev.json)). The HTTP replay against the container below was made before this change, on `fb_dev_answers/rag_w4000`, and has not been repeated.

**The evidence that the service is the evaluated system.** `python -m filing_analyst.evals.api_replay fb_dev_answers rag_w4000` starts the API in replay mode on the eval run's cache namespace and sends all 51 dev questions through `POST /ask`. Every response matches the eval run exactly in answer text, cited pages and context size ([`evals/results/api/replay_fb_dev_answers_rag_w4000.json`](../evals/results/api/replay_fb_dev_answers_rag_w4000.json): 51 of 51 identical). A cached answer is served only for a byte-identical prompt, so a changed context or prompt would have shown up as a 503 or a difference. The refactor can also be checked against the eval itself: `python -m filing_analyst.evals.answers evals/configs/fb_dev_answers.toml --offline` regenerates every `answers.jsonl` from the cache, and `git diff` then shows no change to any answer, only run metadata in `summary.json`.

**Found on the way.** In an environment with no credentials, the first request took 17 to 21 s. The embedding path created the Vertex client before noticing every text was cached. Without a project, the client goes looking for credentials and a project, which is slow. A cached call now never creates a client; `test_cached_calls_never_create_a_client` fails without the fix. In a hand-run check after the fix, without credentials, the first request took about 50 ms.

**Measured locally** (replay mode, 358-filing index), from the two committed replay results:
- startup, mostly loading the index: 18.8 s in-process. It depends on the machine and on whether the index files are in the OS cache.
- retrieval: a median of 32 ms in-process and 37 ms over HTTP against the container.

Live latency is dominated by generation and is not measured yet: it needs the API. A load test against one container comes next.

**The Docker stack, verified.**
- `docker compose up --build` builds a 1.9 GB image, which holds only `src/`, the lock files and the virtual environment. Both containers run as a non-root user.
- The API reports healthy within about 30 s.
- `python -m filing_analyst.evals.api_replay fb_dev_answers rag_w4000 --url http://localhost:8000` replays all 51 dev questions over HTTP against the container: 51 of 51 identical ([`replay_fb_dev_answers_rag_w4000_http.json`](../evals/results/api/replay_fb_dev_answers_rag_w4000_http.json)).
- The Streamlit page was driven headless inside its container against the API, and showed the answer and its cited pages.
- The live override (`compose.live.yaml`) renders the right environment and credential mount, but hasn't been run: it calls Vertex AI.

**A second fix from running it.** uvicorn sets up only its own loggers, so the API's per-request line (lengths and timings, never the question) was silently dropped. The API now attaches a handler at startup, and a test checks that the line is written without the question text.

---

## D-028 Resuming Vertex AI calls after an access cut-off: throttled, in a fixed order

**Context.** On 2026-11-29 the cloud project lost access to Vertex AI for a day. The likely trigger was a new project's burst of about 210k embedding requests, sent 4 at a time; that is unconfirmed.

**Decision.**
- **One setting caps concurrency.** `max_concurrency` (`FILING_ANALYST_MAX_CONCURRENCY`, default 2) bounds embedding batches in flight and the questions the answer runner handles at once. Both were hard-coded at 4.
- **Everything already cached stays free.** Only cache misses reach the API.
- **The queue runs in this order,** so the runs that unblock the most come first. Estimates are deliberately high, from list prices and the committed run summaries; the GCP billing report is the real number.

| # | Run | Calls | Estimate |
|---|---|---|---|
| 1 | `pytest -m live`: one call per model | 2 | < $0.01 |
| 2 | EDGAR index (3,157 chunks), then `edgar_numeric_answers` (32 questions × 3 settings) | embeddings + about 200 | about $1.5 |
| 3 | `review_candidates`, then `edgar_narrative_answers` (18 candidates; whatever passes × 3 settings) | about 70 | about $2 |
| 4 | Arms (D-026): abbreviation retrieval check, `fb_dev_arms`, the EDGAR arm runs, then `compare` | about 300 | about $4 |
| 5 | `fb_test_answers`: the test split's one run (99 questions × 4 settings, D-016) | about 800 | about $6 |
| 6 | `fb_dev_long_context` (1 run) and `fb_dev_thinking` (2 runs), 51 questions each | about 300 with judging | about $10 |
| 7 | Re-judge the unjudged dev answer, and every answer to a disputed gold question with corrected gold (`evals/adjusted.py`, written 2026-12-01) | about 15 | < $0.1 |

The total is about $24 at these estimates, out of a budget of roughly $210.

*Revised by D-030 (2026-12-01): row 6 now runs before row 5, so every dev decision is made before the test split is seen, and row 5 adds a long-context run on test (about $15–20 more).*

**Order rationale.**
- EDGAR first: its runs check the judge against exact XBRL scores (D-022, D-024), and the arms' no-harm check needs them.
- The test split runs once, after the arms are decided, so the final configuration is fixed before test is seen.

**Two reliability fixes found on the queue (2026-12-01).**
- **Request deadline.** A dropped connection stalled the narrative run for an hour: the client had no request timeout, and retries only caught HTTP errors. Requests now time out after `request_timeout_s` (default 300 s, sized for long-context calls), and timeouts and transport errors are retried with the 5xx backoff. They are counted as status 0 in a run's retry tally.
- **Cache readers never block the run.** A progress query on the 1 GB response cache made the rerun's commit fail with `database is locked`: under SQLite's rollback journal, a reader blocks the writer, and Python waits only 5 s. The cache now uses WAL mode with a 30 s busy timeout. A test holds a read transaction open during a write.

Both fixes have tests. Answers cached before each failure were reused on restart, so none was paid for twice.

---

## D-029 Every FinanceBench gold answer is checked the same way, and the check only flags

**Context.** Both disputed gold answers (D-019) were found by reviewing our own misses. A gold error behind an answer the judge accepted is never looked at that way, so adjusted accuracy could only rise. Published audits of FinanceBench report rates of wrong or ambiguous gold, but with different definitions, and we have not reproduced them.

**Decision.** A third model checks all 150 gold answers in one pass, whether we missed them or not (`python -m filing_analyst.evals.gold_check` → [`gold_check.json`](../evals/results/financebench/gold_check.json)).
- **Reviewer:** `review_model` (`gemini-4-hydrogen`), neither generator nor judge. It never sees a system answer.
- **Input:** the question, the gold answer and justification, the benchmark's evidence excerpts and the full text of each evidence page. It works out its own answer first.
- **Verdicts:** supported, wrong, ambiguous or unverifiable.
- **Flags only.** No score changes and the gold is never edited. A dispute still needs a filing quote in `gold_disputes.csv`.
- **Validity check set in advance:** it must flag the two known disputes, 00283 and 00080.

**Result (2026-12-01).** 34 of 150 flagged (22.7%): 19 wrong, 13 unverifiable, 2 ambiguous. Both known disputes are flagged. The rate is 6% on `metrics-generated` questions and about 30% on the two open-ended types. Each flag is grouped by the reviewer's stated reason in [`gold_check_flags.csv`](../evals/analysis/gold_check_flags.csv). The grouping is the author's reading of the reviewer's reasons, checked against filing text only for the first group:

| Group | Flags | What it means |
|---|---|---|
| Filing contradicts the gold | 3 | 00283 and 00080 (known), and **00585, new**: Boeing's 10-K reports an effective tax rate of (0.6)% for 2022 and 14.7% for 2021 (Note 4, PDF page 77); the gold has both signs reversed |
| Precision | 2 | $0.40 for $389M, and $4.60 for $4,625M, in USD billions |
| Definition choice | 7 | The gold is one reasonable reading (ending vs average inventory, parent vs consolidated net income, Ulta's fiscal-year naming) |
| Incomplete or overstated | 11 | The gold's core is right, but it skips part of the question or claims something the evidence doesn't show |
| Evidence insufficient | 11 | The benchmark's evidence pages alone don't support the gold (truncated pages, outside knowledge) |

**What it means.**
- **"Flagged" is not "wrong".** The reviewer is strict, and most flags are about completeness, definitions or the evidence given. Clear errors that the filing contradicts are 3 of 150 (2%), and 5 (3%) with the precision cases.
- **The symmetric check found what the miss-only review couldn't.** 9 dev questions are flagged where our answer was judged correct. One of them, 00585, is a real gold error: our answer used the filing's signs, and the judge accepted the sign difference.
- **It independently flags the cause of a known miss.** All four Ulta "FY2023" questions are flagged, including dev 00606, the fiscal-year naming miss in ERROR_ANALYSIS.
- **Raw accuracy stays the headline.** A flag never changes a score.
- **00585 is now the third dispute** in `gold_disputes.csv`, with the filing quote. It won't move dev accuracy, since our answer is already judged correct; it records a gold error the miss-only review could not find. A test checks that every dispute's quote is on its listed page.

**Run notes.** One reply came back empty and stopped the first pass after 98 verdicts. Empty replies are never cached, so no bad verdict was stored. A later pass hit HTTP 429 on the review model at 2 concurrent requests and finished at 1. All 150 verdicts are cached, and `--offline` rebuilds the report for free.

---

## D-030 An end-to-end review before the test run: fixes, a new run order, and what v2 won't do

**Context.** On 2026-12-01, with retrieval final and the dev, EDGAR and gold-check runs committed, the code, the docs against every result file, the repo and the progress against the original plan were all reviewed. Every headline number matched its result file. What didn't hold up is below.

**Fixed before any further paid run.** Each would have hit the long-context or test runs:
- **A cut-off reply was cached like a good one.** Only empty replies were kept out of the cache, so a reply stopped at MAX_TOKENS mid-JSON would replay on every re-run: a judge error that could never clear, or a broken answer served as normal. Now only replies that finish with STOP are cached.
- **One failing question discarded the whole run.** Rows were written only after every question finished, so a single 400 (likely on a whole-filing prompt) or an offline cache miss lost every answer. A failure is now an `error` row, counted in the summary, and a re-run reuses every cached reply.
- **Smaller ones:** the oracle crashed on a gold page past the parsed end; repeats of a run overwrote each other's results; generation cost left out unjudged answers; a failed question could silently drop the comparison's exact-numeric veto (now any failed question makes the keep decision `incomplete` until it is re-run, caught by the pre-push review); embedding batches that finished after a failed one were paid for but not cached.
- **New in the summaries:** `no_context` (rows that ran with the closed-book prompt, such as the two EDGAR oracle questions with no evidence page), and generation latency p50/p95, so long context can be compared with retrieval on time as well as cost and accuracy.

Every committed summary was rebuilt offline from the cache: every rate and interval is unchanged. A CI test now recomputes each committed summary from its rows.

**Run order changed: every dev run before the one test run.** D-028 had long context and the thinking budget after the test run, which meant neither could change the configuration the test split confirms. The order is now:
1. The arms and their comparison (D-026), unchanged.
2. **Thinking budget** on dev (`fb_dev_thinking`), with this rule written before it runs, from D-010: `rag_w4000_think0` replaces the default budget only if its paired 95% interval on correct includes zero, it loses no more questions than it wins, and its generation costs less. `rag_w4000_think8k` replaces it only if its interval excludes zero in its favour, since it costs more.
3. **Long context** on dev (`fb_dev_long_context`), descriptive only.
4. The test configuration is frozen: kept arms and the thinking choice go into `fb_test_answers.toml`, which is committed before the run.
5. `fb_test_answers`, once, now **with a long-context run** (99 questions, roughly $16–26 for all five settings), so "why retrieval at all?" is answered on test, not just on 51 dev questions.
6. The unjudged dev answer, then adjusted accuracy for dev and test.

**What the original plan promised that v2 won't do.**

| Item | Decision | Why |
|---|---|---|
| A second generator tier (Pro) | Not run | Flash gets 0.92 on dev against an oracle of 0.94, and the dev misses are gold, retrieval and naming issues, not generation. A stronger generator has little to fix. |
| Separate repeat runs | Not run | Each arm run regenerates the questions its arm doesn't touch; flips on those are the run-to-run noise (D-026). |
| Agentic search, query rewriting / HyDE | Not run | Dev error analysis found one retrieval miss (an abbreviation, which has its own arm) and no generation errors (D-025). |
| A second embedding model | Not run | Retrieval was fixed when the test split was scored (D-016). Changing it now would mean tuning on test. |
| Managed RAG service baseline | Not run | Build-vs-buy will be argued in PRODUCT.md from cost and control, not measured. |
| Human-labelled judge validation | Replaced | Cross-model agreement plus exact XBRL scores (D-024). |

**Known limits, recorded rather than fixed** (retrieval is frozen):
- The router reads any 19xx/20xx number as a year and the latest wins ("notes due 2030"), and its year window only looks forward. Both are pinned by tests in `tests/test_route.py`.
- An index directory is written in place, not atomically, and its key has no parser or chunker version. A crash mid-build, or a parser change without a new config, would reuse a stale index.
- The API is a local demo. It now caps live model calls at `max_concurrency`, flags unparsed replies and maps timeouts to 504. Several instances sharing one SQLite cache file are not supported.

**Dev results (2026-12-01).** All on the final dev setup: retrieval at 4,000 words with abbreviation expansion, 51 questions, every answer finished normally (no cut-off replies, no failures).

| Dev (n=51) | Correct | Generation cost | Latency p50 / p95 | Paired vs default |
|---|---|---|---|---|
| **Default thinking budget** | **0.94** [0.86, 1.00] | $1.10 | 5.8 s / 17.8 s | — |
| No thinking (`think0`) | 0.92 [0.84, 0.98] | $0.78 | 3.2 s / 6.2 s | −0.02 [−0.10, +0.04]; 1 win, 2 losses |
| 8,192-token thinking (`think8k`) | 0.96 [0.90, 1.00] | $1.09 | 7.0 s / 19.0 s | +0.02 [0.00, +0.06]; 1 win, 0 losses |
| Long context (whole filing, about 80k words) | 0.96 [0.90, 1.00] | $10.67 | 10.5 s / 23.1 s | +0.02 [0.00, +0.06]; 1 win, 0 losses |

- **Thinking budget: the default stays.**
  - `think0` loses more questions than it wins (00080 and 01009 lost, 00585 won), so it fails the rule above. It is still about 30% cheaper and three times faster at p95: a real option where latency matters more than one question in fifty.
  - `think8k`'s interval doesn't exclude zero (McNemar p = 1.0).
  - The `keep: true` in [`think8k.json`](../evals/results/compare/think8k.json) is `compare.py`'s general arm rule. For thinking budgets, the rule above decides.
- **Long context: no gain, at about 10x the cost.**
  - It answers every question the same way as retrieval except 00585, the question that flips between identical runs.
  - Both settings miss 00283 (disputed gold) and 00606 (Ulta's fiscal-year naming).
  - Pairing: [`dev_long_context.json`](../evals/results/compare/dev_long_context.json), from `python -m filing_analyst.evals.compare --describe`.
  - The test split repeats this comparison on 99 questions.

**Test results (2026-12-01).** `fb_test_answers` ran once, on 99 questions, with the configuration committed before the run (abbreviation expansion on both retrieval settings, the default thinking budget). Every question was answered in every setting, with no failures.

| Test (n=99) | Correct | Generation cost | Latency p50 / p95 | Paired vs final |
|---|---|---|---|---|
| Closed-book | 0.53 [0.42, 0.63] | $0.73 | 9.7 s / 44.4 s | −0.38 [−0.48, −0.28]; 2 / 40 |
| Oracle | 0.91 [0.85, 0.96] | $0.82 | 6.2 s / 18.3 s | 0.00 [−0.05, +0.05]; 3 / 3 |
| Retrieval, 2,000 words | 0.84 [0.76, 0.91] | $1.59 | 7.6 s / 16.0 s | −0.07 [−0.12, −0.02]; 0 / 7, p = 0.016 |
| **Retrieval, 4,000 words (final)** | **0.91** [0.85, 0.96] | $2.33 | 7.9 s / 26.6 s | — |
| Long context | 0.94 [0.89, 0.98] | $19.69 | 12.3 s / 40.2 s | +0.03 [−0.02, +0.08]; 5 / 2, p = 0.45 |

(Wins / losses are questions right only in that setting / right only in the final one; [`test_settings.json`](../evals/results/compare/test_settings.json), from `python -m filing_analyst.evals.compare --describe`.)

- **The dev decisions hold on test.**
  - Retrieval matches the oracle.
  - 4,000 words beats 2,000 (D-018): 5 of its 7 gains are questions where the income statement didn't fit in 2,000 words.
  - Long context isn't significantly better, at about 8x the cost. It wins 5 and loses 2. Two of its wins are questions that don't name the company or year, where the long-context setting is handed the right filing (ERROR_ANALYSIS).
- **Cut-off replies.** 6 of 495 answers stopped at the 4,096-token output limit, 3 of them in the final setting. They are judged as returned and not re-run: re-running only failures on test would be choosing results after seeing them. Counting all 3 as wrong, the final setting is 0.89. Summaries now report them as `cut_off`.
- **No test result changes v2.** The misses are analysed in [ERROR_ANALYSIS.md](ERROR_ANALYSIS.md). What they suggest goes into the next design (D-031): explicit fiscal periods, asking which company or filing when a question doesn't say, and retrying a reply that hits the limit.

---

## D-031 The system becomes a research assistant over SEC filings, and retrieval becomes one of its tools

**Context.** By 2026-12-01, retrieval on FinanceBench was close to its ceiling. On dev, retrieval at 4,000 words with abbreviation expansion scored 0.94. The whole filing as context scored 0.96 at about 10x the generation cost. The only question that separated them (00585) flips between identical runs. The dev error analysis found one retrieval miss and no generation errors (D-025). On this benchmark, no further technique can show a gain larger than run-to-run noise. Analysts also ask questions FinanceBench doesn't cover: several companies and years, ratios, screening, what changed between filings, figures from earnings releases.

**Decision.** Extend the system to those questions as described in [PRODUCT.md](PRODUCT.md), in the order of [ROADMAP.md](ROADMAP.md).
- **One agent with five tools:**
  - `xbrl_facts`, SQL over XBRL company facts;
  - `search_filing`, the v2 retrieval pipeline inside one filing, indexed on demand;
  - `edgar_fulltext`;
  - `read_section`;
  - `calculator`.

  Plus a verifier that checks every figure against its source, and parallel workers for peer comparisons only.
- **Retrieval stays, as a tool.** It is still needed for:
  - narrative, KPI and non-GAAP questions, which XBRL doesn't cover;
  - earnings releases, which have no XBRL statements;
  - finding the page behind a figure;
  - controlling cost, since reading whole filings cost about 10x more on dev for no measurable gain.
- **Three evaluation levels:**
  - FinanceBench evaluates `search_filing` (the v2 results, frozen at the `v2.0` tag);
  - a new analyst set, built and split before any agent code runs on it, evaluates the system, and every ablation runs on it;
  - the 27 public Finance Agent Benchmark questions serve as an outside reference.
- **Every component has a keep rule written before it runs, as in v2.** That includes each tool, the verifier and the parallel workers. Among them, the tool ablation (XBRL only, text only, both, whole sections in place of search) tests this decision's claim that retrieval earns its place.

**Alternatives.**
- *Move to a harder public benchmark only.* The Finance Agent Benchmark is the closest to analyst work, but only 27 questions are public, and its leaderboard is scored on a private test set. That is too few for paired ablations, so it is a reference, not the development set.
- *Long context in place of retrieval.* Measured on dev: no gain, at 10x cost and 2x latency.
- *More techniques on FinanceBench* (query rewriting, a second embedder). No failure on dev for them to fix, and retrieval is frozen since the test split was scored (D-016).
- *Several agent roles.* More prompts and more coordination errors. Parallel workers are tested only where the per-company work is independent.

**What would change it.** If the tool ablation shows text search adds nothing on the analyst set, `search_filing` is dropped from the agent and kept only as the v2 result. If the single agent matches the parallel workers on comparisons, the workers are removed.

**v2 carries on unchanged:** the FinanceBench test answer run happens once, with the setup frozen by D-030 (ROADMAP step 1).

---

## D-032 The analyst set: design fixed before any question is generated

**Context.** D-031 needs a harder evaluation than FinanceBench: questions across companies and years, ratios, screens, narrative and earnings releases, with gold that doesn't depend on hand labelling (D-024). This entry fixes the set's design before it is built, and it is committed before any agent code runs on the set (ROADMAP step 2).

**Companies.** 33 companies in 11 peer groups of three ([`analyst_companies.csv`](../evals/datasets/analyst_companies.csv)): retail, software, semiconductors, hardware, internet, pharma, staples, industrials, energy, consumer discretionary and banks.
- **Fiscal years.** 14 of the 33 don't end their fiscal year in December, chosen on purpose: Walmart, Target, Costco, Microsoft, Oracle, Salesforce, NVIDIA, Apple, Cisco, Dell, Procter & Gamble, Deere, Nike and Starbucks.
- **XBRL concepts.** They use different concepts for the same line, for example `Revenues` against `RevenueFromContractWithCustomerExcludingAssessedTax`.
- **Banks.** Their statements have no gross profit, operating income or capex lines, so most ratio questions don't apply to them.
- **ExxonMobil is left out.** Its ticker now points to a new holding company's CIK, and its filing history sits under the old one.

**Filings.** Each company's 10-Ks for fiscal 2023–2026, found through companyfacts and downloaded from EDGAR ([`analyst_filings.py`](../src/filing_analyst/datasets/analyst_filings.py)). That is 111 filings, because December-year companies haven't filed fiscal 2026 yet.

**Fiscal-year labels are the company's own.** That is how analysts ask. The label is the year of the period end moved back a week, so a 52/53-week year ending January 1 belongs with the December before it. Then each company's usual offset is added. The check found two traps:
- **Target names a year by the calendar year it starts in.** Its fiscal 2024 ended February 1, 2025.
- **SEC's `fy` field is wrong for Salesforce's latest 10-K.** It says 2025 for the year ended January 31, 2026, which the company calls fiscal 2026.

Every disagreement with SEC's label is listed in `evals/results/analyst/filings_check.json`.

**Question types and where their gold comes from:**

| Type | Gold | Built by |
|---|---|---|
| single, trend, ratio, peer, screen | XBRL values as reported in a named 10-K, matched by accession; kept only if every input is printed in that 10-K's text | `analyst_questions.py`, no model |
| unanswerable, false premise | Mechanical absence checks (a line the company doesn't report, such as Pfizer's operating income), or an XBRL change in the other direction | `analyst_questions.py`, no model |
| earnings release | A figure from an 8-K Exhibit 99.1, matched to the same quarter's XBRL in the later 10-Q; dropped if they differ | `analyst_releases.py`, no model |
| narrative | An MD&A driver sentence, filtered mechanically and reviewed by a third model, as in D-024 | `analyst_narrative.py`, model review only |
| change detection | The difference between two years' Item 1A risk-factor headings | **cut**: see below |

**Numeric gold rules.**
- A single figure or ratio comes from that year's own 10-K.
- A trend or screen takes both years from the later 10-K, as the company itself compares them.
- Peer and screen questions leave out comparisons too close to call. For peers, that is a gap under 0.5 points between the top two on a percentage, or under 2% of the leader's value on an amount. In a screen, a change under 0.3 points is left out of the list, and a screen needs at least 8 companies left, with at least one that fell and one that didn't.
- A percentage of a base of zero or less isn't computed. Boeing's FY2024 operating cash flow was negative, which would make its capex "−18.5% of operating cash flow". A percentage change from a base of zero or less isn't computed either: a loss growing from $2.2B to $11.8B is "+436%" by the formula.
- Questions are drawn with a fixed seed per type, so the selection never changes.
- Tolerances follow judge-v2: money within 1%, percentages within 0.1 points (0.2 for a percentage change), per-share amounts within one cent.

**Split.** After all types are built, the set is split about one third dev and two thirds test, stratified by type, with a fixed hash the way FinanceBench is split (D-009). The split is committed before any agent code runs. Every agent decision uses dev only, and test runs once (ROADMAP step 6).

**Numeric part built (2026-12-02).** [`analyst_numeric.jsonl`](../evals/datasets/analyst_numeric.jsonl) has 203 candidates: 66 single, 33 trend, 65 ratio, 29 peer and 10 screen. Only 3 were dropped (Target FY2023 buybacks not printed; two gross-margin screens with fewer than 8 usable companies), and every drop is listed in [`numeric_build.json`](../evals/results/analyst/numeric_build.json). Two filings needed handling before that:
- **Wells Fargo's statements aren't in its 10-K's main document.** The 10-K incorporates the annual report by reference. The statements are in a second inline-XBRL document named after the filing's schema, and the two documents swap roles between FY2024 and FY2025. `analyst_filings exhibits` saves that document and appends its pages. Without it, 47 Wells Fargo candidates failed the printed check.
- **Starbucks prints millions with one decimal** ($31,339.3). The printed check accepts that form too. Without it, 46 Starbucks candidates failed.

A spot check of the gold against the printed lines covered Target's start-year labels, Salesforce FY2026, Caterpillar, EOG's oil-and-gas capex, Starbucks, JPMorgan and the Wells Fargo statements. Every input matched its filing's line.

**Unanswerable, false premise and earnings releases built (2026-12-02), all without a model:**
- **14 unanswerable** ([`analyst_numeric.jsonl`](../evals/datasets/analyst_numeric.jsonl)). Each asks for a line the company doesn't report and that can't be computed from what it does:
  - gross margin for Oracle, EOG, McDonald's and the three banks;
  - operating income for Pfizer, Johnson & Johnson, Chevron, Nike, JPMorgan and Wells Fargo;
  - inventory turnover for Salesforce and Netflix.

  Both checks must hold: none of the line's XBRL concepts is reported, and the 10-K's text never names it. That is why Alphabet's gross margin isn't asked: it prints no "gross profit" line, but revenue minus cost of revenues gives it.
- **17 false premise.** Each asks why a figure moved one way when, by the later 10-K, it moved the other way by 5% or more. The gold states the actual change.
- **32 earnings releases** ([`analyst_releases.jsonl`](../evals/datasets/analyst_releases.jsonl), [`analyst_releases.py`](../src/filing_analyst/datasets/analyst_releases.py)). For each company's latest 10-Q, the release is the last 8-K with Item 2.02 filed between the quarter's end and the 10-Q.
  - The gold is the 10-Q's XBRL value for the three-month quarter, kept only if the release prints it. Metrics rotate across revenue, net income and diluted EPS.
  - The exhibit is found by its type on the filing's index page (`EX-99.1`, or `EX-99` and `EX-99.01` for some filers), because file names vary: Walmart's release is `earningsreleasefy27q3.htm`.
  - Quarters are named by the company's fiscal year, so Microsoft's quarter ended September 30, 2026 is "the first quarter of fiscal 2027".
  - Walmart is dropped: its release prints no figure that matches the 10-Q exactly.
  - Which 8-K and 10-Q each question uses is recorded in [`releases_found.json`](../evals/results/analyst/releases_found.json).

**Narrative built (2026-12-02).** No model writes these questions ([`analyst_narrative.py`](../src/filing_analyst/datasets/analyst_narrative.py)).
- **Where they come from.** MD&A explains each change in a fixed form ("Europe net sales increased during 2026 compared to 2025 primarily due to higher net sales of iPhone, Services and Mac"). A candidate is such a sentence, and its gold is the sentence itself.
- **Mechanical filters:**
  - one sentence with one direction verb;
  - no year other than the filing's fiscal year and the one before;
  - only amounts and period words between the line and its verb, so the line's name isn't cut short;
  - a heading glued onto the sentence is removed;
  - the line is explained in only one such sentence in the filing.
- **The uniqueness rule changed once.** It first allowed a line explained once in each direction. The reviewer then failed one of two Cisco "total gross margin" questions and passed the other. Since a line explained twice is ambiguous either way, the rule now drops it.
- **Review.** The review model (`gemini-4-hydrogen`) checked 33 candidates with the D-024 rules, and 30 passed ([`narrative_review.json`](../evals/results/analyst/narrative_review.json)). The 3 failures were a fragment of a note reference, a comparison year the question didn't name, and the ambiguous Cisco case. At most two are kept per company. They come from 18 companies, because the others' MD&A doesn't use the fixed form.

**Change detection is cut** (ROADMAP priority 2). Extracting risk-factor headings from the 10-K HTML worked for four of five companies tried, and found no section for Microsoft. The gold is the problem. Companies reword headings between years: Apple shortened "…depend significantly on global and regional economic conditions and adverse economic conditions can materially adversely affect…" to end at "conditions". A mechanical difference calls the shortened heading new, and deciding when two headings are the same risk is a judgment the gold rules avoid (D-024). The type can return with the `read_section` tool (ROADMAP step 3), scored by a rubric instead of exact gold.

**One rebuild before any agent code, after the pre-push review.**
- **What the review found.** It caught that the Boeing ratio above had entered one peer question and two screens, and that trends didn't check the base's sign. No committed trend hit the second problem.
- **What changed.** With both guards in place, the rebuild changed exactly three questions: the Boeing peer question was replaced, and the two capex-to-cash-flow screens were rebuilt without Boeing. No other gold changed, and the release and narrative files came out byte-identical.
- **The re-freeze.** The split was frozen again, with the same counts, before any agent code ran.
- **Tests.** The review also asked for tests of every rule above, and of the narrative filters and release naming. They are in `tests/test_analyst_set.py`.

**The split is frozen** ([`analyst_split.json`](../evals/datasets/analyst_split.json), [`analyst_set.py`](../src/filing_analyst/datasets/analyst_set.py)). 296 questions: **100 dev and 196 test**.
- It is stratified by type and hashed on question text, so renumbering a type can't move a question.
- Each question's fingerprint is recorded. `python -m filing_analyst.datasets.analyst_set check` fails if any question is added, removed or changed.

| Type | Dev | Test |
|---|---|---|
| single | 22 | 44 |
| trend | 11 | 22 |
| ratio | 22 | 43 |
| peer | 10 | 19 |
| screen | 3 | 7 |
| release | 11 | 21 |
| narrative | 10 | 20 |
| unanswerable | 5 | 9 |
| false premise | 6 | 11 |

**Known limits.**
- The questions are generated from templates, so their wording is more regular than an analyst's. Narrative and earnings-release questions add free text, and the Finance Agent Benchmark (D-031) is the outside reference for natural phrasing.
- The set uses each company's 10-K as reported. A figure later restated is scored against the original, and the question says which fiscal year it means.

---

## D-033 The agent's tools: plain functions with fixed contracts, built and tested before the agent

**Context.** PRODUCT.md gives the agent five tools. ROADMAP step 3 builds them as plain functions, with typed inputs and outputs and tests that need no model. Then the agent (step 4) and its ablations (XBRL only, text only, both) compare the same tools, and each tool's correctness is established on its own before it is judged inside an agent.

**Contracts.** Every result carries what an answer must cite.

| Tool | Input | Output | Cites |
|---|---|---|---|
| `xbrl_facts` | read-only SQL over one table of reported facts | at most 200 rows | concept, period, form, accession for each value |
| `search_filing` | company, form, fiscal year or period, query | the best excerpts from that one filing, within a word budget | filing and page |
| `edgar_fulltext` | phrase, forms, date range, companies | matching filings | company, form, filing date, accession |
| `read_section` | company, fiscal year, 10-K item (1, 1A, 7, 7A, 8) | the item's text | filing and pages |
| `calculator` | an arithmetic expression over named inputs | the result and each step | the inputs' own citations, passed through |

**Choices.**
- **SQL for XBRL, not a fixed lookup.** A screen across 30 companies or a three-year trend is one query in SQL and many calls through a lookup tool. The connection is read-only, takes one SELECT, returns at most 200 rows and times out. The table has the fiscal-year label computed as in `analyst_filings` (D-032), so the model never has to work out what Target calls a year, plus a concept map for metrics tagged under several concepts. Whether a fixed lookup would do better is a question for the step 4 ablations, not this step.
- **Company identifiers.** Tickers resolve to SEC CIKs through SEC's own ticker list, cached. A ticker that now points somewhere else (ExxonMobil, D-032) is a known limit.
- **One EDGAR client** for submissions, documents, filing indexes, full-text search and company facts. It sends the declared user agent, stays under SEC's 10 requests per second, retries server errors, and caches every response on disk. The analyst set's builders (D-032) keep their own fetch code: it produced the frozen set and stays as it was.
- **Filing indexes are built on demand.** The first `search_filing` call for a filing fetches, parses, chunks and embeds it, with the v2 settings: 256-word chunks, `gemini-embedding-001`, a 4,000-word budget (D-011, D-016, D-018).
  - The cache key includes the parser and chunker versions, and the index is written to a temporary directory and renamed. That fixes the two index limits recorded in D-030.
- **The calculator parses, it doesn't evaluate.** The expression is checked against a small grammar (numbers, named inputs, + − × ÷, parentheses), never passed to `eval`.

**Checks for this step** (ROADMAP step 3):
- every tool has unit tests that need no network or model;
- `read_section` reports, for the analyst set's 111 10-Ks, how many of Items 1A, 7 and 8 it finds;
- `search_filing`, given the right filing, must reproduce v2's FinanceBench dev retrieval numbers for a known filing;
- the v2 single-shot pipeline and closed-book run on the analyst dev split, as the baseline the agent must beat.

**Built (2026-12-02), part one: the tools that need no model** (`src/filing_analyst/tools/`). Part two is D-034.
- **EDGAR client** (`edgar.py`): the full-text search, filing lists, filing indexes by document type, documents and company facts, behind one throttled, retried, disk-cached `get`. A live full-text search for "tariff refund" in 2026 10-Ks returned 38 filings.
- **`xbrl_facts`** (`facts.py`): DuckDB with a `facts` table and a `metrics` concept map. The analyst set's 33 companies load 1,005,313 rows in 18 seconds, from the same company-facts snapshot their gold came from. A check through SQL gives Target's fiscal 2025 operating cash flow as $6,562M (the analyst-set gold), Salesforce a fiscal 2026, and Johnson & Johnson's year ended January 1, 2023 the label 2022.
  - **The guard.** A regex screens for one SELECT, refusing writes, `ATTACH`, `COPY`, `INSTALL` and functions such as `read_csv`. The engine enforces the rest: the connection is read-only with DuckDB's external access turned off.
  - **Why the engine has to enforce it.** The pre-push review found that the regex alone let a query read files. DuckDB treats a quoted path as a table (`SELECT * FROM 'notes.csv'`), and functions not on the list (`parquet_scan`, `sniff_csv`) read files too; a read-only connection doesn't stop either.
  - **The test.** It creates the files, shows a plain connection reads them, and then shows the tool refuses with DuckDB's permission error. It fails if the setting is removed.
  - Results stop at 200 rows, and a query is interrupted after 10 seconds.
  - **Labels for years no 10-K headed.** A period is labelled from the nearest year end a 10-K reported, on or after it, counting back a whole year at a time. A first 10-K's comparative years, and any year between two 10-Ks, therefore get their own labels. The first version gave them all the first 10-K's label, so `fiscal_year = 2023` could return three different years. The review caught it, and a test now covers it. Over the 33 companies' full histories, no fiscal-year label now covers more than one annual period.
- **Filing resolver** (`filings.py`): a company and fiscal year give a 10-K. Analyst-set filings are read from their saved documents. Any other filing is found through its XBRL fiscal-year labels and the filing list, then downloaded with any Exhibit 13. A live check resolved and read Home Depot's fiscal 2025 10-K, which is outside the set.
- **`read_section`** (`sections.py`) cites pages 1-based, like every other citation in the repo (the first version was off by one, also caught in review). Over the analyst set's 111 10-Ks it finds Item 1 in 105, Item 1A in 111, Item 7 in 107 and Item 8 in 108 ([`sections_check.json`](../evals/results/analyst/sections_check.json)). Getting there took three heading forms beyond "Item 7. Title":
  - no space after the punctuation ("ITEM 7.MANAGEMENT'S", Alphabet);
  - a heading laid out as two table cells ("ITEM 1A. | RISK FACTORS", Walmart, Cisco, Pfizer and Deere). The table of contents uses three cells, the third a page number;
  - a title with no "Item" label at all (Intel, McDonald's), accepted for Items 1A, 7, 7A and 8. "Business" is too common a subheading to accept for Item 1.

  Not found: Item 1 for ConocoPhillips and McDonald's, Item 7 for Costco, Item 8 for Intel. An item found is often short when the filing points elsewhere, for example Item 8 to statements at the back of the filing. That is why only 79 Item 8s reach 200 words, and the tool returns those pointers as they are.
- **`calculator`** (`calc.py`): numbers, named inputs, + − × ÷ and powers, parsed and checked before any arithmetic. Calls, attributes, unknown names, division by zero, huge exponents and complex results are refused.

41 new tests cover them, with no network or model, including the resolver's choice of 10-K, its Exhibit 13 and page numbering across both documents.

## D-034 `search_filing`, its regression check, and the v2 baseline on analyst dev

**Context.** ROADMAP step 3, part two: the last tool, a check that it loses nothing against v2, and the number the agent has to beat.

**Built (2026-12-02).**
- **`search_filing(ticker, fiscal_year, query)`** (`tools/search.py`) returns the best passages of one 10-K, with 1-based pages and a word budget (8 passages and 3,000 words by default). It uses the final v2 settings: 256-word chunks with a filing header, dense search over the top 50, abbreviation expansion on the query (D-011, D-018, D-026).
  - **Indexes are built on first use,** one per filing. The directory name holds the index settings, the parser version, the chunker version and a hash of the company name and every page's number and text. A change to any of them builds a new index instead of reusing a stale one; the parser and chunker versions are new constants in `ingest/`. That fixes the stale-index limit recorded in D-030.
  - **Writes are atomic.** An index is saved under a temporary name and renamed. A failed build leaves no index to load, and a build that loses a race to another one keeps the winner. Two tests cover this, and seven tests cover the module in all, with no network.
  - **Narrower than D-033's table.** It takes a ticker and a fiscal year and searches 10-Ks only. Other forms and quarterly filings wait until the agent needs them. Earnings releases can be searched through `search_document`.
- **Regression check** (`evals/search_filing_check.py`, [`search_filing_check.json`](../evals/results/analyst/search_filing_check.json)). Given the right filing, `search_filing` reproduces v2's single-document dev retrieval (`fb_dev_chunking`, 256 words, dense): all 51 questions in 41 filings, every metric identical to the committed summary, including the evidence-level ones (hit@1 0.5686, hit@5 0.9216, hit@10 0.9412, MRR@20 0.7267, hit@2,000 words 0.9216). It runs from the embedding cache only, so it cost nothing. Dense scores are per chunk, so a per-filing index and a filtered shared index must rank the same chunks, and they do.
- **An `analyst` corpus** (`datasets/analyst_corpus.py`): 111 10-Ks and 33 earnings releases, about 35,000 chunks. The v2 router, unchanged, names the right companies for all 296 questions. The answer runner takes `dataset = "analyst"` and scores every question with a numeric gold against it as well as with the judge.

**The baseline** ([`analyst_dev_baseline`](../evals/results/answers/analyst_dev_baseline/), config `analyst_dev_baseline.toml`, 100 dev questions, the v2 pipeline as frozen: routing by company and year, abbreviation expansion, 4,000 words).

| Setting | Correct (95% CI) | Declined | Without the 2 gold errors below | Cost | Median latency |
|---|---|---|---|---|---|
| Closed book | 0.29 [0.20, 0.38] | 0.61 | 0.30 | ~$0.85 | 6.9 s |
| v2 pipeline | **0.94 [0.89, 0.98]** | 0.05 | 0.96 | ~$2.15 | 6.1 s |
| Oracle (gold pages) | 0.98 [0.95, 1.00] | 0.00 | 1.00 | ~$1.83 | 4.9 s |

**What the baseline says.**
- **Single-filing questions are already solved.** The v2 pipeline gets every single, trend, release, narrative and false-premise question right, and 21 of 22 ratio questions. The oracle shows the generator isn't the limit either.
- **Five of the six misses are in questions that span filings; the sixth is a gold error.** The five are declines on two peer and three screen questions: 4,000 words can't hold three to ten companies' filings, and the model correctly says the excerpts lack a company. Peer was 8 of 10, screen 0 of 3. One of the screens (`analyst_screen_007`) also has a gold error (below), so four genuine misses remain once the gold errors are set aside. The sixth miss is `analyst_ratio_034`, a single-company ratio whose gold is wrong.
- **So the agent has little to win on single-filing questions.** Its room is the 13 dev questions that compare companies, plus cost and latency. Step 4's keep rules must therefore report the multi-company questions as their own subset, next to the overall number, and say beforehand how large a win on them counts. The paired interval on 13 questions will be wide. That is a property of the set, and the write-up has to say so.
- **Closed book declines 61% of the time** rather than guess. Where it answers, it is mostly wrong on figures from a specific filing (trend 0.09, narrative 0.10, release 0.00), and it does best on peer questions (0.80), which a model can guess from general knowledge. Unanswerable questions score 1.0 in every setting, because a decline is the right answer there.

**A gold error found by the baseline.** `analyst_ratio_034` (J&J's R&D as a share of revenue, gold 0.6%) was missed by the v2 pipeline and the oracle alike, both answering 17.7%. J&J tags its total R&D as `ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost`; the concept the builder used holds only acquired in-process R&D, $483M. Two more questions use the same inputs: `analyst_screen_007` on dev and `analyst_screen_008` on test. Both models agreeing against the gold is what exposed it, and the check of R&D questions across the set found no other company with this pattern (Chevron's and ConocoPhillips's tiny ratios are their real, small R&D lines).
- **Handling.** The set is frozen (D-032), so the three questions are listed with their reasons in [`analyst_gold_errors.json`](../evals/datasets/analyst_gold_errors.json) and not edited. Results report raw accuracy and accuracy without them (`evals/analyst_adjusted.py`, [`analyst_dev_baseline.json`](../evals/results/adjusted/analyst_dev_baseline.json)). The test split's run reports both too.
- **Why the builder missed it.** Its check that every input is printed in the filing passes for this value, since $483M is printed. It confirms a number exists, not that the concept is the line a reader means. The test split was not looked at for model results; only its gold inputs were read, to find the third question.

**Other facts from the runs.**
- Oracle had two cut-off or unparseable replies on the largest peer and screen prompts, and 5 questions with no evidence page, which ran with the closed-book prompt (the unanswerable ones, as in D-024).
- The full run took 135 minutes at `max_concurrency` 2, and 16 judge requests were retried after HTTP 504 (6, 8 and 2 across the three runs). Building the corpus index took about 28 minutes and about $2 of embedding; it is cached.
- Judge and numeric scorer agree on 93% of closed-book and 94% of v2 answers (93% before the scorer fix, D-047).

## D-035 One agent with tools, and the rules its ablations are judged by

**Context.** ROADMAP step 4. The v2 pipeline scores 0.94 on analyst dev (D-034). Its misses are peer and screen questions that span several filings (8 of 13 right), and nothing else except one gold error. So the agent has to show it wins where the pipeline can't, without losing the single-filing questions the pipeline already gets right. **This section was written before any agent code or run.**

**Design.**
- **One agent, one loop.** The model gets the question and the tool declarations, and calls tools until it calls `final_answer` (answer, answerable, citations). A plain text reply with no tool call is taken as the final answer. Several tool calls in one reply are all run, and their results go back together.
- **Tools:** `xbrl_facts` (SQL), `search_filing`, `read_section`, `calculator` (D-033, D-034). `edgar_fulltext` is left out: no analyst-set question asks which filings mention a term, and it needs the live network on every call, which breaks exact replay. It joins when a question type needs it.
- **Limits per question:** a step limit (12 by default), a token budget (400,000 input tokens summed over steps) and a time limit (600 s of the model's own call time, which is recorded with each cached turn, so a replay stops where the live run did). On the last step the model may call only `final_answer`. A question that hits a limit without an answer is recorded as declined, with the reason.
- **Trace:** every step records the tool, its arguments, the result size, latency and tokens. The trace is stored with the answer.
- **Replay.** The response cache key includes the whole message history and the tool declarations, tool results included, so a run replays exactly and offline.
- **The answer runner is unchanged** apart from a new `context = "agent"`: the same judge, the same numeric scorer, the same summary, plus steps and tool calls per question. The excerpts a question's tool calls returned count as its context, so `evidence_in_context` means "a gold page was shown to the agent", and it is low by design for an agent that answers from XBRL alone.

**Arms on analyst dev** (100 questions, all with the calculator). They answer ROADMAP step 4's first question, whether retrieval still earns its place.

| Arm | Tools |
|---|---|
| `all` | `xbrl_facts`, `search_filing`, `read_section` |
| `no_sections` | `xbrl_facts`, `search_filing` |
| `no_search` | `xbrl_facts`, `read_section` (a whole section in place of search) |
| `xbrl_only` | `xbrl_facts` |
| `search_only` | `search_filing` |

**Keep rules.** A net question is questions right with the arm and wrong without it, minus the reverse, paired by id. Gold-error questions (D-034) are left out of every count here.
1. **The agent beats the v2 pipeline** only if, with the best arm: it gains at least 3 net questions on the multi-company subset (peer and screen, 12 questions without the gold error; the pipeline gets 8), **and** loses no more than 1 net question on all the others. Intervals are reported, and with 12 questions they will be wide; the rule does not wait for significance. If the rule isn't met, the agent doesn't replace the pipeline, and the write-up says so.
2. **A tool stays in the default set** only if dropping it loses at least 2 net questions overall, or at least 2 on the type that uses it. Otherwise it goes: ties go to the simpler set. Comparisons: `all` against `no_sections` (`read_section`), `all` against `no_search` (`search_filing`), `no_search` against `xbrl_only` (`read_section`'s value without search), and `search_only` against `all` (`xbrl_facts`).
3. **Cost breaks ties and justifies drops.** An arm within 1 net question of another and at least 25% cheaper per question replaces it.
4. **The step limit** is then tried at 6, 12 and 20 on the winning tool set. The smallest limit within 1 net question of 20 is kept.
5. **Regression on FinanceBench dev:** the final agent must not score below the pipeline's 0.94 by more than 2 net questions of 51. This runs once, on the final configuration.
6. **Nothing here touches the test split.** It runs once, in step 6, with the configuration these rules choose.

**Update to D-035 (2026-12-02): run 1 of the tool arms had a defect, fixed before any decision was taken from it.** The first run of the five arms ([`analyst_dev_agent_run1`](../evals/results/answers/analyst_dev_agent_run1/)) scored 0.99 (`all`), 0.97 (`no_sections`), 0.90 (`no_search`), 0.91 (`xbrl_only`) and 0.97 (`search_only`). Reading the answers showed 15 of the 500 were placeholders: "dummy", "test", "N/A", "temp" or an empty string (none in `all`, 2 in `no_sections`, 9 in `no_search`, 3 in `xbrl_only`, 1 in `search_only`). All came from the forced final turn, where a model that hadn't finished researching has to call `final_answer` anyway. Eight of the ten questions `no_search` lost against `all` were of this kind, so the arm differences mixed the tools' value with this defect.
- **The fix**, the same for every arm: the forced turn's system prompt says the budget is spent and asks for a full answer from what was found, with "missing" and `answerable` false when the filings don't cover it. If the reply is still under 25 characters, one retry spells the reason out. It changes only forced turns, so every earlier turn replays from the cache.
- **What it is and isn't.** It is a repair to a harness defect, found by reading answers, and applied to all arms alike before the keep rules are read. It is not tuning: the prompt for ordinary turns, the tools and the limits are unchanged. Run 1's files and comparison are kept, and the rules below are applied to the corrected re-run.

**Second update to D-035 (2026-12-02): replaying the re-run offline failed for 25 to 44 questions per arm, and the cause was in `xbrl_facts`.** An offline replay of the corrected arms hit cache misses at the second turn of many questions. The tool result the agent saw on replay differed from the one it saw live: DuckDB ran each query on several threads, and a `DISTINCT` or `GROUP BY` without `ORDER BY` came back in a different row order from run to run. The agent then saw different text, so its next request had a different cache key. A new test reproduces it (1.5 million rows, 8 repeats) and fails without the fix.
- **The fix:** the query runs on one thread, so the order repeats. It is the same data and the same SQL, so no answer changes except through row order.
- **Consequence.** Cached turns whose tool results had come back in another order don't replay, so those questions are generated again. The arms are re-run once more, and every number from before this note is superseded by that run (the two earlier runs' files are kept only for the first, in `analyst_dev_agent_run1`). Replaying exactly is a stated requirement (PRODUCT.md, requirement 6), and this is the first time a test of it caught a leak.
- **Latency** is now the model's recorded call time, so a replay reports the live run's latency and not the wall clock of reading the cache.

**Third update to D-035 (2026-12-02): an empty turn is no longer scored as a decline.** One `all` question ended on a turn that returned nothing (the model spent its whole output budget thinking, finish reason `MAX_TOKENS`). It was judged "declined", which counts as correct on an unanswerable question, so silence earned credit; and since a cut-off turn is never cached, the question could not replay offline. An empty non-final turn now triggers the same forced final answer as a spent budget. A cut-off turn is still not cached (D-030), so a question that contains one regenerates that turn on replay, and an offline replay reports that question as an error row. That is rare (1 question in 500 here) and stated.

**Results of the tool arms (2026-12-02)** ([`analyst_dev_agent`](../evals/results/answers/analyst_dev_agent/), [`agent_tools.json`](../evals/results/compare/agent_tools.json); 100 dev questions, replayed offline with no error rows). "Adjusted" leaves out the two dev gold errors (D-034).

| Setting | Correct | Adjusted | Peer and screen (12) | Generation cost | Median model time | Mean steps |
|---|---|---|---|---|---|---|
| v2 pipeline | 0.94 | 94/98 | 8 | ~$1.9 | 6 s | 1 |
| `all` | 0.99 | 98/98 | 12 | ~$12.0 | 91 s | 7.0 |
| `no_sections` | 0.99 | 98/98 | 12 | ~$11.0 | 157 s | 6.6 |
| `no_search` | 0.98 | 97/98 | 12 | ~$19.2 | 108 s | 8.9 |
| `search_only` | 0.98 | 97/98 | 12 | ~$11.7 | 66 s | 5.8 |
| `xbrl_only` | 0.91 | 90/98 | 12 | ~$11.5 | 85 s | 8.7 |

- **Rule 1, the agent against the pipeline: met.** Plus 4 net questions on peer and screen (`peer_006`, `peer_017`, `screen_001`, `screen_002`), none lost elsewhere.
- **`read_section`: dropped.** `all` against `no_sections`: 0 net.
- **`search_filing`: kept.** XBRL alone loses 8 narrative questions. Against `no_search` it is only 1 net question, because a whole section can stand in for search, at about 1.7 times the cost; rule 3 picks the cheaper arm.
- **`xbrl_facts`: kept, which departs from rule 2.** `no_sections` against `search_only` is 1 net question (`release_006`), and the rule drops a tool that adds fewer than 2. It is kept as the working default anyway, decided by the author on 2026-12-03, because dev can't tell the two apart: every setting with search answers all the comparison questions, and XBRL's case rests on screens over many companies, which dev barely has. This is not evidence that it helps. The stress set (D-036) re-tests `no_sections` against `search_only` under the same rule, and that result is binding.
- **Working default:** `xbrl_facts`, `search_filing`, `calculator`.
- **How much to read into these.** The agent costs about 6 times the pipeline for 4 questions in 98, all of one kind. The paired interval for `all` against the pipeline is [0.01, 0.10]. Model time was measured with 10 questions running at once and a heavy tail of stalled calls, so latency comparisons between arms are rough, and the 600 s limit ends more questions in a slow hour than in a fast one.

**Rule 5 needed an adapter (2026-12-03), written before its run.** The rule was written without checking that the agent can reach FinanceBench's documents, and it can't: 11 of the 51 dev questions need a 10-Q, 8-K or earnings release that `search_filing` doesn't cover, the years are mostly older, and the XBRL store holds only the analyst set's 33 companies. For this check only, `search_filing` searches the benchmark's own filings by company, year and form (`agent/financebench_search.py`), with the same per-filing indexes and settings. The loop, prompt, limits and the other tools are unchanged. `xbrl_facts` will return nothing for most of these companies, so the check measures the loop with text search, not the XBRL tool. The comparison is `fb_dev_arms/rag_w4000_abbrev`, the final v2 pipeline.

**Step limit (rule 4, 2026-12-03): 6.** On the working default ([`agent_steps.json`](../evals/results/compare/agent_steps.json)):

| Step limit | Correct | Adjusted | Hit the limit | Generation cost | Median model time |
|---|---|---|---|---|---|
| 6 | 0.98 | 97/98 | 61 of 100 | ~$6.6 | 19 s |
| 12 | 0.99 | 98/98 | 8 (and 13 on model time) | ~$11.0 | 157 s |
| 20 | 0.99 | 98/98 | 2 (and 3 on tokens) | ~$13.2 | 25 s |

- 6 is within 1 net question of 20 (it loses `analyst_peer_017`), so the rule keeps it. At 6 steps most questions end on the forced final turn, so that turn's quality now carries the agent.
- Against the pipeline, 6 steps still meets rule 1, with no room to spare: plus 3 net questions (11 of 12 on peer and screen against 8).
- **Latency correction.** The 12-step arm's 157 s median came from slow hours on Vertex, not from the agent: the 6- and 20-step runs, with the same tools, have medians of 19 s and 25 s. The model times in the tool-arm table above shouldn't be compared between rows, and no decision used them.
- The agent costs about 3.5 times the pipeline at 6 steps ($6.6 against $1.9 per 100 questions).

**Regression on FinanceBench dev (rule 5, 2026-12-03): met** ([`fb_dev_agent`](../evals/results/answers/fb_dev_agent/), [`agent_financebench.json`](../evals/results/compare/agent_financebench.json); the final configuration, 51 questions).

| Setting | Correct | Generation cost | Median model time |
|---|---|---|---|
| v2 pipeline | 48/51 (0.94) | ~$1.1 | |
| Agent, 6 steps | 47/51 (0.92) | ~$3.4 | 24 s |

- Net −1 question (it wins `financebench_id_00585`, loses `00080` and `00299`); the rule allows −2. The paired interval is [−0.08, +0.04].
- **This is the weaker side of the agent.** On single-filing questions about documents it wasn't designed around, it is no better than the pipeline at about three times the cost.
- 43 of 51 questions hit the step limit and were answered on the forced turn. On `00299` that turn returned an empty answer even after its retry, so the repair of run 1's defect doesn't catch every case. More steps might help here; the step limit was chosen on analyst dev and is not re-tuned on this check.
- The first attempt raised errors on two questions: the model cited a filing whose PDF isn't on disk, and evidence matching tried to open it. A missing filing now counts as not evidence, with a test.

**Step 4 in sum.** The agent replaces the pipeline for questions that compare companies (11 of 12 against 8 on analyst dev) and costs more everywhere (about 3.5 times at 6 steps). On single-filing questions it adds nothing. Whether the product should route single-filing questions to the pipeline is a question for step 7, with the stress set's results in hand.

## D-036 More agent techniques are tried, each against a rule written first

**Context.** The all-tools agent scores 0.99 on analyst dev (D-035), up from the pipeline's 0.94, with the five misses of the pipeline fixed. PRODUCT.md rules out extra agent roles unless they win, and the plan is to try the common production patterns anyway and keep only those that do. **This section was written before any of them was built or run.**

**The measurement problem.** Dev has one real miss left, and the gold-error questions. A technique can't show an accuracy gain there. Two changes:
1. **A harder dev set ("stress"),** from the same automatic builders as the analyst set (D-032): peer and screen questions over 5 to 8 companies, multi-year trends for several companies, and ratios needing two or more inputs per company. Gold comes from XBRL as before, with the same checks, and no model writes or answers anything. It is frozen, with fingerprints, before any technique runs, and gets its own result files. It is dev-side: the test split stays untouched until step 6.
2. **Faithfulness as a metric.** The share of figures in an answer that appear in the fact or page the answer cites, checked by a program (the value, allowing rounding and unit scale), with no model. It can move when accuracy can't.

**Candidates**
| # | Technique | What is built |
|---|---|---|
| 1 | Verifier | Extract each figure and its citation from the answer. Check it against the tool results the agent saw, by program. A failed figure goes back to the agent once to correct or drop. |
| 2 | Orchestrator with parallel workers | For a question naming several companies, one worker per company runs the single agent's loop on its part. The orchestrator combines the results and does the cross-company arithmetic. |
| 3 | Plan-then-execute | One call writes a plan (companies, years, tools, the calculation). The agent runs it and may deviate, saying why. |
| 4 | Critic | One call reads the question, the trace and the answer, and returns "ok" or a revision. |
| 5 | Self-consistency | Three samples at temperature above zero, and the majority answer. Tried only if 1 to 4 leave failures it could fix. |

**Keep rules.** "Net questions" are paired by id, with gold-error questions left out. Each candidate is compared with the single agent at its chosen tool set, on analyst dev and on stress, and must also not lose on FinanceBench dev (more than 1 net question of 51).
- **Accuracy path:** at least 2 net questions on stress and no net loss on analyst dev.
- **Faithfulness path** (verifier and critic): at least 5 points more figures confirmed on stress, with no more than 1 net question lost anywhere.
- **Efficiency path** (orchestrator, plan): within 1 net question on both sets and at least 25% lower median latency or cost per question.
- A candidate is judged on its own against the single agent. A kept candidate becomes part of the baseline for the next, in the order above.
- A candidate that meets no path is removed, and the write-up reports what it cost and what it did.

**The stress set, built and frozen (2026-12-03), before any run on it** (`datasets/analyst_stress.py`, [`analyst_stress.jsonl`](../evals/datasets/analyst_stress.jsonl), fingerprints in [`analyst_stress_frozen.json`](../evals/datasets/analyst_stress_frozen.json)). 60 questions, 12 of each type, every one over at least 5 non-bank companies: highest or lowest ratio, which ratios fell, which figure grew most, which ratios are above a level, and one ratio for the group together. Gold comes from the analyst set's code and checks (D-032); no model writes or answers anything. Johnson & Johnson is never asked about R&D (D-034). Inputs with large swings were read before freezing and are real events (Boeing's loss year, AMD's growth, capital spending at NVIDIA and Oracle). The check that a value is printed in its filing has the same limit as before: it confirms the number, not that the concept is the line a reader means, so a wrong gold can still surface and would be listed, not edited.

Two departures from the wording above, fixed with the set: the screen questions list 8 to 11 companies, not 5 to 8, because the analyst set's screen builder needs at least 8; and the "multi-year trends" are one-year changes from a fiscal year to the next, for 5 to 8 companies, since both years then come from one filing's own comparative figures.

**Runs on it** (`analyst_stress.toml`): the v2 pipeline, the oracle, the agent as D-035 left it (`xbrl_facts`, `search_filing`, calculator, 6 steps), and the same without `xbrl_facts`. The last two re-test `xbrl_facts` under D-035's rule 2: it stays only if dropping it loses at least 2 net questions here. That result is binding.

**A 12-step run added before the full runs (2026-12-03).** A two-question trial showed the 6-step agent using all its steps on a six-company question and then returning an empty or placeholder answer. The step limit of 6 was chosen on questions about one to a few companies. `agent_s12` is the same agent with 12 steps, so that a technique tried later is not credited for what a larger budget alone would give. The `xbrl_facts` re-test stays at 6 steps, as written above. The trial's two questions are part of the full runs.

**Results before any technique (2026-12-03).** 60 questions each; cost is a high estimate from list prices; latency is the median recorded per question. Paired figures are in [`compare/stress.json`](../evals/results/compare/stress.json).

| Setting | Correct (95% interval) | Declined | Cost per 100 | Median latency |
|---|---|---|---|---|
| v2 pipeline | 0.07 (0.02 to 0.13) | 0.92 | $2 | 8 s |
| Agent, 6 steps | 0.77 (0.65 to 0.87) | 0.20 | $11 | 43 s |
| Agent without `xbrl_facts`, 6 steps | 0.62 (0.48 to 0.73) | 0.32 | $19 | 39 s |
| Agent, 12 steps | 0.85 (0.77 to 0.93) | 0.13 | $29 | 65 s |
| Oracle (evidence pages given) | 0.97 (0.92 to 1.00) | 0.00 | $9 | 19 s |

- **`xbrl_facts` stays, now by the rule.** With it against without it: 13 wins, 4 losses, +9 net (p = 0.049), against the 2 needed. This settles the departure recorded in D-035.
- **12 steps against 6:** 10 wins, 5 losses (+5 net, p = 0.30) at about 2.7 times the cost. The interval includes no difference.
- **The step budget binds.** All 60 of the 6-step runs and 55 of the 12-step runs ended on the forced last step. Declines are the main failure: the 6-step agent was wrong on 2 questions and declined 12.
- **Screens over 8 to 11 companies are the weakest type** (0.58 for both agents).
- **No wrong gold found.** One question no setting got right, `analyst_stress_combined_004`; its inputs and arithmetic were rechecked (51.6%). The oracle's reply to it was cut off, and the agents declined it or answered wrong.
- **Limit on the oracle:** 10 of its 60 replies were cut off at the output limit, including both it got wrong. It is a reference point here and no keep rule uses it.
- **Limit on replay:** cut-off or empty replies are never cached (D-030), so an offline replay cannot rebuild those 10 oracle questions and 1 12-step question. The pipeline and the two 6-step agent runs replay exactly. The committed files are the live results.
- A network outage failed 66 questions in the first full run; the re-run answered them from the same cache.

**A second bar for the techniques, written before any is built.** The 6-step agent is short of budget on this set, so a technique could pass the accuracy path just by spending more. On stress, the accuracy path therefore also requires no net loss against the 12-step agent.

**The faithfulness metric, before the verifier is built (2026-12-03)** (`evals/faithfulness.py`, [`faithfulness/stress.json`](../evals/results/faithfulness/stress.json)). A figure is a money amount or large count in the answer. It is confirmed when a cited page prints it, or the facts table holds it under the cited filing and concept. Percentages are left out: the ratios here are computed and appear in no filing. Agent answers now keep their XBRL citations, which were dropped before. The values the model writes inside a citation are never used.

| Setting on stress | Figures confirmed |
|---|---|
| Agent, 6 steps | 1015 of 1201 (84.5%) |
| Agent, 12 steps | 1495 of 1650 (90.6%) |
| Agent without `xbrl_facts` | 1008 of 1143 (88.2%) |
| Oracle | 1166 of 1229 (94.9%) |
| v2 pipeline (mostly declines) | 98 of 98 |

- Two faults were fixed after reading unconfirmed figures, before any technique existed: LaTeX hid scale words, and a bare "$9,447" under an "in millions" heading did not match its fact.
- Cut-off replies carry no citations and are left out. One 12-step question that does not replay has no XBRL citations kept.
- A computed difference or sum counts as unconfirmed, the same for every setting.
- **A second bar, as for accuracy:** a larger budget alone raises the share by 6 points, so the faithfulness path also requires a share at least as high as the 12-step agent's.

**The verifier as built, before its first run (2026-12-03).** After the agent's final answer, a program looks for each figure in what the answer cites. If any is missing, the agent gets one more `final_answer` turn naming them, with no further tool calls; an empty revision leaves the first answer. Two points to read the result with:
- It departs from the table above, which says figures are checked against the tool results the agent saw. It checks them against what the answer cites, because that is what a reader can follow.
- The check is the faithfulness metric's own. A higher share is therefore expected by construction. What the run measures is how far the model can fix its figures and citations when told, what that does to accuracy, and what it costs.

Each verifier run replays its base run's cached turns, so the two differ only by the extra turn.

**Verifier result: kept, by the faithfulness path (2026-12-03).** Paired figures are in [`compare/verifier.json`](../evals/results/compare/verifier.json).

| Set | Correct, without → with | Wins, losses | Answers sent back | Cost per 100 | Median latency |
|---|---|---|---|---|---|
| Stress (60) | 46 → 46 | 0, 0 | 30 | $11.0 → $13.2 | 43 → 50 s |
| Analyst dev (98, gold errors left out) | 97 → 97 | 0, 0 | 44 | +16% | 18 → 22 s |
| FinanceBench dev (51) | 47 → 47 | 0, 0 | 27 | +19% | 24 → 30 s |

- **Faithfulness on stress: 84.5% → 93.5%** (+9.0 points; 5 needed, and above the 12-step agent's 90.6%). No question was lost on any set by the judge, which is what the rules count. It becomes part of the baseline for the next candidates.
- **No change in judged accuracy,** at about 20% more cost.
- **The exact numeric scorer did move, and that is mostly about format.** On stress it went from 4 to 8 of its 12 questions. In the 4 gained, the first answer wrote its percentages only as LaTeX `\%`, which the scorer does not read; the judge had marked all 4 correct both times. On analyst dev it gained one question and lost one (`analyst_single_065`, `analyst_false_premise_005`), both judged correct both times. The scorer was not changed, so numeric scores of agent answers here can understate them.
- **Part of the gain is removal, not correction.** Counting each value once per answer, unconfirmed values fell from 159 to 66; 56 of the unconfirmed ones were simply no longer stated. Confirmed values went from 817 to 802: 52 were dropped, many of them restatements, and others were added.
- **The gain is expected by construction,** as noted before the run: the verifier and the metric use one check. It shows the figures can be traced, not that the answer is more often right.
- **A fault found in the run, fixed after it:** two of the revisions were not answers ("Please hold on, querying facts.", "I need to retrieve the facts first."), since the extra turn cannot call tools. A revision that states no number now leaves the first answer. Only those two rows were rebuilt, offline, from the same cache; accuracy did not change, and the share moved from 95.8% (as first run) to 93.5%.

**The orchestrator as built, before its first run (2026-12-03)** (`agent/orchestrator.py`). One call names the companies; with 2 to 12, each gets a worker (the single agent's loop, 6 steps, asked only about that company), run in parallel, and a combiner with only the calculator answers from their reports and citations. With one company it is the single agent. The combiner's answer goes through the verifier, now part of the baseline.
- **Compared with** the 6-step agent with the verifier (`agent_verify`) on stress, analyst dev and FinanceBench dev. The accuracy path also needs no net loss against the 12-step agent on stress, as above.
- **Efficiency path:** cost and median latency are taken against `agent_verify`. Latency is the recorded model time of the naming call, the slowest worker and the combiner.
- Net questions are counted by the judge, as for the verifier; the numeric scorer is reported beside it.

**Orchestrator results (2026-12-03): kept, by the accuracy path.** Paired by id with gold-error questions left out; figures in [`compare/orchestrator.json`](../evals/results/compare/orchestrator.json) (all ids) and [`faithfulness/orchestrator.json`](../evals/results/faithfulness/orchestrator.json).

| Set | Against | Correct | Wins / losses | Median latency | Cost per 100 | Questions split |
|---|---|---|---|---|---|---|
| Stress (60) | 6 steps + verifier | 46 → 55 | 12 / 3 | 50 → 169 s | $13 → $71 | 60 |
| Stress (60) | 12 steps | 51 → 55 | 8 / 4 | 65 → 169 s | $29 → $71 | 60 |
| Analyst dev (98) | 6 steps + verifier | 97 → 98 | 1 / 0 | 22 → 26 s | $8 → $11 | 12 |
| FinanceBench dev (51) | 6 steps + verifier | 47 → 47 | 0 / 0 | 30 → 35 s | $8 → $8 | 0 |

- **The rule:** +9 net on stress (at least 2 needed), no loss on analyst dev, +4 net against the 12-step agent, none lost on FinanceBench. The efficiency path is not met: it costs more and is slower.
- **The margin over a larger budget is thin.** Against the 12-step agent, 8 wins and 4 losses on 60 questions cannot be told apart from no difference. The orchestrator also uses about twice that agent's input tokens, so this run does not separate the structure from the extra budget.
- **Screens gained most:** 7 → 11 of 12 against the 6-step agent; peer comparisons did not move (9 → 9).
- **How it fails now.** Of the 5 stress misses, 3 are a worker that reported nothing usable for one company (one report held only placeholder text), which the combiner then refused to guess around; 1 is a combiner that returned no answer; 1 is a wrong sum from one extra amount.
- **Faithfulness fell a little on stress:** 91.2% of figures confirmed, against 93.5% with the verifier on 6 steps and 90.6% with 12 steps.
- **Latency is rough.** It is recorded model time, includes retries after server timeouts (some calls took over 300 s), and these runs had more calls in flight than the runs they are compared with. FinanceBench and the unsplit analyst dev questions replay the single agent's cache.
- **For the product:** on the 12 split analyst dev questions the median went from 25 s to 95 s and input tokens roughly tripled, for one more correct answer. It earns its cost on many-company questions that a single agent cannot finish, not on every comparison. Where to draw that line is left to step 7, with the routing question.
- **From here** the orchestrator is part of the baseline for the remaining candidates.

**Plan-then-execute as built, before its first run (2026-12-03).** One call writes a plan of at most 150 words (companies, years, tools, concepts, calculation, no figures). The orchestrator's naming call is unchanged; every agent (workers, combiner, or the single agent) gets the plan with its task and may depart from it, saying why.
- **Compared with** the orchestrator with the verifier on stress, analyst dev and FinanceBench dev, under the same two paths. The accuracy path needs at least 2 more net questions on stress than the orchestrator's 55 of 60, and no net loss on analyst dev.
- **Efficiency path:** within 1 net question on both, and at least 25% lower median latency or cost per question than the orchestrator, on stress.

**A change of judge, and the bar for it, written before grading (2026-12-04).** On a new cloud project every call to `gemini-4-argon` was refused with a rate limit, so grading could not continue with it. The candidate replacement is `gemini-3.1-pro-preview`, which is not the generator.
- **Check:** it re-grades the saved answers of the verifier and orchestrator runs on stress, analyst dev and FinanceBench dev (`evals/rejudge.py`).
- **It is accepted if** it agrees with the old judge on correct against not correct for at least 97% of them, and also marks not correct at least 80% of those the old judge marked not correct.
- **If accepted,** the plan-then-execute comparison uses it on both sides; verdicts from the two judges are never paired with each other. Earlier results keep the old judge's numbers.
- **Result: accepted.** 419 of 422 agree (99.3%), and 29 of the old judge's 30 not-correct answers stay not correct ([`rejudge`](../evals/results/rejudge/gemini-3.1-pro-preview.json)). One change matters: on stress it passes an unfinished answer the old judge failed, so the orchestrator scores 56 of 60 under it, not 55.
- **What changed besides the judge:** these runs are on the new project. Many-call runs hit rate limits, and failed questions were re-run from the cache.

**Plan-then-execute results (2026-12-04): not kept; the efficiency path is met on paper only.** Both sides graded by the new judge, gold-error questions left out; faithfulness in [`faithfulness/plan.json`](../evals/results/faithfulness/plan.json).

| Set | Correct, orchestrator → with plan | Wins / losses | Median latency | Input tokens per question | Figures confirmed |
|---|---|---|---|---|---|
| Stress (60) | 56 → 55 | 3 / 4 | 169 → 123 s | 351k → 383k | 91.2% → 95.8% |
| Analyst dev (98) | 98 → 98 | 0 / 0 | 26 → 52 s | 51k → 56k | 95.6% → 94.5% |
| FinanceBench dev (51) | 46 → 46 | 1 / 1 | 35 → 34 s | 37k → 40k | 87.6% → 90.5% (corrected 2026-12-06) |

- **Accuracy path:** not met (-1 net on stress, 2 needed).
- **Efficiency path:** by the letter, met: within 1 net question on both sets and 27% lower median latency on stress. But the latency drop is not the plan's doing. The plan makes as many model calls or more (48.2 → 49.0 per stress question); the calls themselves were faster (mean 10.9 → 6.3 s; calls over 100 s: 12 → 2), because the two runs were made on different days and cloud projects. On analyst dev, latency doubled.
- **Cost, which does not depend on the service, rose:** about 9% on stress, and more tokens on every set.
- **Decision (the author's): removed, a departure from the letter of the rule.** A clean latency test would have re-run the orchestrator under the same conditions, at about the cost of another stress run, for a change that adds calls and tokens. The code and findings are kept in [`experiments/plan_then_execute/`](../experiments/plan_then_execute/README.md); the saved answers stay with the other results.

**The critic as built, before its first run (2026-12-04)** (`agent/critic.py`). After the orchestrator and verifier, one call reads the question, every tool call with its result (cut to equal shares above 300,000 characters) and the answer, and replies ok or gives a revised answer. A revision with no number is ignored; citations stay as they were.
- **Compared with** the orchestrator, replaying its cache, so the two differ only in the critic's call. Both graded by `gemini-3.1-pro-preview`; the orchestrator's labels are those of the judge check.
- **Accuracy path:** at least 2 net questions on stress over the orchestrator's 56 of 60, no net loss on analyst dev. **Faithfulness path:** at least 5 points more figures confirmed on stress than its 91.2%, with no more than 1 net question lost anywhere.

**Critic results (2026-12-04): kept, by the accuracy path.** Gold-error questions left out; faithfulness in [`faithfulness/critic.json`](../evals/results/faithfulness/critic.json).

| Set | Correct, orchestrator → with critic | Wins / losses | Answers revised | Critic input tokens per question | Figures confirmed |
|---|---|---|---|---|---|
| Stress (60) | 56 → 59 | 3 / 0 | 5 | +83k (on 351k) | 91.2% → 91.9% |
| Analyst dev (98) | 98 → 98 | 0 / 0 | 0 | +14k (on 51k) | 95.6% → 94.9% |
| FinanceBench dev (51) | 46 → 46 | 0 / 0 | 1 | +10k (on 37k) | 87.6% → 87.6% (corrected 2026-12-06) |

- **The rule:** +3 net on stress (2 needed), nothing lost elsewhere. The faithfulness path is not met. Three wins and no losses is a small count (p = 0.25 by an exact sign test).
- **What it fixed:** all three wins were answers that said a company's figures were missing when the tool results held them (Starbucks, EOG Resources, Nike). It repairs the orchestrator's main failure, a worker report that lost data, because it reads the tool results and not the reports.
- **Cost:** about a quarter more input tokens, and about 15 s on a stress question (median).
- **The replay was not exact:** 9 stress answers the critic left alone still differ from the saved orchestrator answers, so some orchestrator calls were made again. None of those changed a label; all three wins are revisions the critic made.

**Self-consistency: not tried (2026-12-04).** It was to be tried only if failures remained that it could fix. One stress question is still wrong, so it cannot gain the 2 net questions the accuracy path needs, and it would multiply the cost several times. Step 5 ends here: verifier, orchestrator and critic kept; plan-then-execute removed.

**What these numbers are.** The stress set is a development set and is now close to its ceiling; each technique was kept against it. The held-out test split in step 6 is the first measure that none of them was chosen on.

**A review before the freeze (2026-12-06).** An end-to-end review of step 5 found four problems.
1. **The faithfulness metric could not read FinanceBench pages.** It looked up cited pages only in the analyst corpus, so a FinanceBench page citation never confirmed a figure. The FinanceBench shares in the plan and critic tables above were wrong, and are corrected there: 87.6% for the orchestrator, not 16.9%. No keep decision used them, since the faithfulness path is judged on stress. The verifier itself reads each dataset's own pages and was not affected. The analyst and stress shares do not change.
2. **The judge default still named `gemini-4-argon`,** which the current project refuses. The new judge was set only through an environment variable. Each eval config now names its judge (`judge_model`, per config or per run), and the default is `gemini-3.1-pro-preview`. Runs graded by argon pin it, so an offline re-run finds their verdicts. A test checks that every committed run's config names the judge its summary records.
3. **Model calls in flight had no limit.** The runner answers 2 questions at once, but each orchestrated question starts a worker per company, so the stress runs had over 20 calls in flight, and the new project answered with rate limits. One limit now covers all generation and chat calls in a process (8 by default). Time spent waiting for a slot is not recorded as latency.
4. **The critic's revision bypassed the verifier.** The critic runs after the verifier, and its revision kept the first answer's citations. A revised answer could therefore state figures that nothing it cites holds, which PRODUCT.md says the system never returns.

**The critic's revision, checked: built and judged by this rule, written before its run (2026-12-06).**
- **Change:** the critic's `review` call can cite sources, in the same form as `final_answer`. A revision keeps the first answer's citations and adds its own. The verifier then checks the revision. Figures it can't find go back to the critic once, in a second `review` call that must correct, cite or drop them. A second revision with no number leaves the first one.
- **Runs:** `orchestrator_critic_checked` on stress, analyst dev and FinanceBench dev. It replays the orchestrator's cache, so only critic calls are new. Graded by `gemini-3.1-pro-preview`.
- **It replaces the unchecked critic if** it still meets the critic's accuracy path against the orchestrator: at least 2 net questions on stress over 56 of 60, no net loss on analyst dev, and no more than 1 lost on FinanceBench dev.
- **If it does not,** the unchecked critic stays, and PRODUCT.md records that its revisions are not verified.
- **Also reported:** the share of figures confirmed on each set, and on the revised answers alone; answers sent back; cost.

**The checked critic's results (2026-12-06): it replaces the unchecked critic, by the rule above.** Both graded by `gemini-3.1-pro-preview`, gold-error questions left out; faithfulness in [`faithfulness/critic_checked.json`](../evals/results/faithfulness/critic_checked.json).

| Set | Correct: orchestrator → checked critic | Wins / losses | Revised | Sent back by the verifier | Figures confirmed: unchecked → checked | On the revised answers alone |
|---|---|---|---|---|---|---|
| Stress (60) | 56 → 59 | 3 / 0 | 5 | 1 | 91.9% → 94.0% | 87.3% → 99.3% |
| Analyst dev (98) | 98 → 98 | 0 / 0 | 1 | 1 | 94.9% → 95.7% | 85.0% → 100% |
| FinanceBench dev (51) | 46 → 46 | 0 / 0 | 1 | 0 | 87.6% → 87.6% | (no figures) |

- **The rule is met:** +3 net on stress (2 needed), nothing lost on analyst dev or FinanceBench dev. The three wins are the same questions the unchecked critic won, and no compared question has a different label.
- **What the check changed:** the revisions now cite what they add. On the revised answers, unconfirmed figures fell from 21 of 166 to 1 of 153. Two revisions were sent back, and both came back revised.
- **Cost:** about the same as the unchecked critic: its input tokens per question are unchanged (84k on stress), plus two second calls in 211 questions.
- **The runs replayed the orchestrator's cache;** only critic calls were new, since its prompt changed. The unchecked critic's run is removed from the configs, and its results stay on disk.

---

## D-037 The setup is frozen, and the analyst test split is run once

**Context.** Step 5 ended with the verifier, the orchestrator and the critic kept, and the critic's revision checked by the verifier (D-036). The analyst test split (196 questions, split before any agent code existed, D-032) has not been run by any setting. **This section and [`analyst_test.toml`](../evals/configs/analyst_test.toml) are committed before the run.**

**The frozen agent ("final").**
- Tools `xbrl_facts`, `search_filing` and `calculator` (D-035), 6 steps per agent.
- The orchestrator: one call names the companies, and with 2 to 12 of them, a worker per company and a combiner with the calculator (D-036).
- The verifier on the final answer, then the critic, whose revision the verifier checks.
- Generator `gemini-3.8-flash`, default thinking budget; judge `gemini-3.1-pro-preview`, `judge-v2`, named in the config.

**Runs, in this order:**
| Run | What it is | Why it is on test |
|---|---|---|
| `rag_w4000` | The v2 pipeline (D-034) | The baseline the agent has to beat |
| `oracle` | The gold evidence pages | The ceiling for retrieval |
| `agent_verify` | The single agent with the verifier | What the orchestrator and critic add, held out. It also bears on routing simple questions to the cheaper agent (step 7). |
| `final` | The frozen agent | The headline |

`final` replays `agent_verify`'s cache, as on dev, so questions it does not split differ from the single agent only by the critic.

**What is reported (no setting changes after the run):**
- Accuracy for each run with 95% bootstrap intervals, overall and by question type. Raw accuracy is the headline.
- **Primary comparison:** `final` against `rag_w4000`, paired by id, with the paired interval and an exact McNemar test.
- **Secondary:** `final` against `agent_verify` in the same way. The result for the questions the orchestrator split is given apart.
- Faithfulness of cited figures for the agent runs; cost per 100 questions; median and p95 latency.
- The exact numeric scorer, beside the judge.

**Gold errors.** One known gold error is a test question (`analyst_screen_008`, D-034). Paired comparisons leave it out, and raw figures include it. New gold errors are looked for only among the misses, as on dev. They are listed and never edited, and they are left out only of a second figure marked as adjusted, since this check can only raise the score.

**Failures.** A question that fails for an infrastructure reason (network, rate limit) is re-run from the same cache. Answers that were written are never re-generated.

**Not in this run.** The 27 public Finance Agent Benchmark questions cover 41 companies, 5 of them in this corpus. They also need 8-K exhibits, merger documents, transcripts and stock prices, and are graded by a weighted rubric. The frozen agent would mostly decline them. They will be run after this test, as a separately labelled extension: the agent with EDGAR-wide filing tools and a rubric grader. They are reported as a reference, not as a test of this frozen setup.

**How the run went (2026-12-06 to 12-07).**
- **Paused once, deliberately,** after the baseline had finished and with about 15 oracle questions cached. The other runs were resumed with `--only`, so the baseline was not run again. The baseline records the freeze commit `ce69a50` and the single agent `c53edaa`, which differs from it only in the compare tool. The oracle and the final agent record `66a9949`, the commit of the pass that filled their failed questions: that pass overwrote the run's own commit (also `c53edaa`). It now keeps the run's commit and records its own beside it (`fill_git`).
- **Five oracle questions failed in the judge, not the answer:** `gemini-3.1-pro-preview` spends part of its 1,024-token output budget thinking, and on five unanswerable questions its reply was cut off mid-JSON. A cut-off reply is never cached, so the judge now asks such a reply once more with 8,192 tokens. A reply that finished the first time keeps its cache key, so no verdict already given changes. Dev and stress never hit it.
- **A network outage failed 66 of the final agent's questions** (DNS errors). They were re-run with a new `--fill-errors` mode, which re-runs only the failed questions from the same cache and keeps every written row as it was. A plain re-run would have re-asked any reply that was not cached, and so could have changed answers already written. The oracle's five were filled the same way. No run has a failed or unjudged question.
- The latency of those 66 questions was measured after the outage, under the same limits.

**Results (196 test questions, judged by `gemini-3.1-pro-preview`).** Cost is a high estimate from list prices and includes replayed calls. Latency is the recorded model time per question. Figures: [`compare/analyst_test.json`](../evals/results/compare/analyst_test.json), [`faithfulness/analyst_test.json`](../evals/results/faithfulness/analyst_test.json).

| Setting | Correct (95% interval) | Declined | Exact numeric score | Figures confirmed | Cost per 100 | Latency p50 / p95 |
|---|---|---|---|---|---|---|
| v2 pipeline | 0.934 (0.898 to 0.969) | 0.056 | 0.92 | | $2 | 6 / 21 s |
| Oracle (evidence pages given) | 0.980 (0.959 to 0.995) | 0.005 | 0.95 | 88.9% | $2 | 6 / 40 s |
| Single agent with verifier | 0.985 (0.969 to 1.000) | 0.005 | 0.95 | 92.0% | $8 | 35 / 137 s |
| **Final agent** | **0.995 (0.985 to 1.000)** | 0.000 | 0.95 | 90.2% | $16 | 46 / 173 s |

- **The exact numeric score is as rescored by D-047** (as run: 0.89, 0.91, 0.90 and 0.90). The scorer had read full dollar amounts as millions.
- **The intervals are percentile bootstrap,** as every summary reports them. Near 1.0 that is too narrow; D-049 gives exact ones (final agent 0.972 to 1.000, single agent 0.956 to 0.997).
- **Primary comparison, final against the v2 pipeline:** +5.6 points (paired interval +2.6 to +8.7), 11 wins and no losses, exact McNemar p = 0.001, on 195 questions (the known gold error left out). All 11 wins are peer and screen questions over several companies. The pipeline declined 11 of its 13 misses, which is how it fails on these.
- **Secondary, final against the single agent:** 2 wins and no losses (p = 0.5). The interval includes no difference. Both wins are peer questions where the single agent reached its step limit and returned an empty answer or the placeholder "dummy". The orchestrator split them by company.
- **The 26 questions the orchestrator split** carry the whole difference: the pipeline gets 14 of the 25 compared, the single agent 23, the final agent 25. On the other 170, the final agent and the single agent give the same verdicts. Those answers replay the single agent's, plus the critic.
- **The critic revised 3 answers,** all screens. In two of them, the combiner had said a company's data was missing when the tool results held it (Starbucks, Chevron), the failure it fixed on stress.
- **Faithfulness is a little lower for the final agent** (90.2% against 92.0%). Why was not examined, since no rule uses it on test; on stress it went the other way.
- **Cost:** the final agent costs about 2 times the single agent and 8 times the pipeline per question. Its median latency is 46 s against 35 s.

**Gold errors found among the misses.** Every setting but the oracle missed `analyst_ratio_053` (EOG's fiscal 2024 free cash flow), and the oracle was passed only for a hedge (below). The gold takes capital expenditures to be only *additions to oil and gas properties* ($5,353M). The cash flow statement also lists additions to other property, plant and equipment ($1,019M). So the gold answer, $6,790M, leaves out part of the capital spending, and the agents' $5,771M uses both lines. This is the defect found in dev, a concept that holds only part of the line a reader means. The finding is the author's reading of the filing; the gold is not edited. It is listed in [`analyst_gold_errors.json`](../evals/datasets/analyst_gold_errors.json) under `found_on_test`. Compare runs therefore still leave out only the error known before the run. The judge was also not consistent here: it passed the oracle's answer, which gave $6,790M as an alternative, and failed the final agent's, which did the same.

| Adjusted (both gold-error questions left out, 194) | Correct |
|---|---|
| v2 pipeline | 183 (0.943) |
| Oracle | 190 (0.979) |
| Single agent with verifier | 192 (0.990) |
| Final agent | 194 (1.000) |

Raw accuracy is the headline. Since only misses were checked, the adjustment favours the settings that missed these questions; the oracle, which was judged correct on both, falls slightly (0.980 raw, 0.979 adjusted).

**What this shows, and what it doesn't.**
- On held-out questions, the agent beats the v2 pipeline, and the gain is where the design says it should be: questions that span several companies. On the 170 questions the orchestrator did not split, the agent and the pipeline give the same verdicts; the pipeline was already strong on single-filing questions (D-034).
- **This set is near its ceiling for agents:** the single agent already scores 0.985. The test cannot separate the orchestrator and critic from a cheaper single agent, except on the 26 split questions. For routing (step 7), the evidence is: split questions gain from the orchestrator; on the rest, the single agent gives the same verdicts at about half the cost.
- The questions are built from templates by the same code as dev and stress (D-032), so this is a held-out split of one distribution, not an outside benchmark. A peer comparison can also be guessed: with no documents, the model got 8 of 10 on dev (D-034). The Finance Agent Benchmark extension is the outside reference.

**Found in review (2026-12-08); no result changes.**
- **Most answers are written on the forced last step.** 94 of the final agent's 196 test answers stopped at the step limit, 1 after an empty turn, and 101 ended on their own ([`final/summary.json`](../evals/results/answers/analyst_test/final/summary.json)). The single agent with the verifier stopped at the limit on 103 ([`agent_verify/summary.json`](../evals/results/answers/analyst_test/agent_verify/summary.json)). On the last allowed step the model may only call `final_answer` (D-035), so most of these are complete answers written on that turn: all but one of the final agent's 94 were judged correct, and the miss is the gold error above. The rate matches dev, where the 6-step limit was chosen (61 of 100 for the single agent, [`no_sections_s6`](../evals/results/answers/analyst_dev_agent/no_sections_s6/summary.json); 59 for the final setup, [`orchestrator_critic_checked`](../evals/results/answers/analyst_dev_agent/orchestrator_critic_checked/summary.json)). For a question the orchestrator split, the reason is the combiner's; a worker that stopped at its limit is not counted. The API shows the reason in `stopped`.
- **The system prompt names a tool the final agent lacks.** The instructions in `agent/loop.py` say to "use search_filing or read_section", but `read_section` was dropped (D-035) and the final tool set (`no_sections`) does not hold it. The model made no `read_section` call in the test run: a call would have come back as an unknown tool, and the traces in [`final/answers.jsonl`](../evals/results/answers/analyst_test/final/answers.jsonl) have none. The prompt is part of every cache key, so changing it would end exact replay of the frozen agent; it is left as run.

---

## D-038 The Finance Agent Benchmark's public questions: an outside reference, with EDGAR-wide tools and a rubric grader

**Context.** The analyst test (D-037) is a held-out split of questions this project generated. The outside reference planned since D-031 is the public sample of the Finance Agent Benchmark (Vals AI), v2.1: 27 questions, each with a rubric of 3 to 14 weighted criteria. The questions name 41 companies, only 5 of them in the analyst corpus. Answering them needs 10-Ks, 10-Qs and 8-K exhibits (earnings releases, merger announcements), and 7 also need stock prices. **This entry is written before any tool is built or any question is run.**

**What is run.** The frozen agent of D-037, with the same orchestrator, verifier, critic, model, 6-step limit and prompts, but with tools that reach any company on EDGAR. No setting is tuned on these questions.
- `xbrl_facts`: the same SQL tool, over a separate facts store (so the analyst runs' store is untouched). It is loaded before the run with the companyfacts of every company the questions name, taken from their ticker references by a program.
- `list_filings`: a company's filings in a date range: form, date, accession, 8-K items and exhibits.
- `search_filing`: search one filing document (a 10-K, a 10-Q, or an 8-K exhibit) by meaning, returning passages with page numbers. Each document is indexed on first use.
- `calculator`, unchanged.
- The system prompt names the new tools; the agent's loop is otherwise unchanged. There is no price tool and no web search.

**Grading.** The benchmark's own grader (a judge jury on the Vals platform) is not public. Each answer is graded here by `gemini-3.1-pro-preview` against its rubric: one call per question returns met or not met for each criterion.
- **Score:** the severity-weighted share of criteria met, 0 to 100, averaged over questions with a 95% bootstrap interval.
- **All must-pass:** the share of questions that meet every must-pass criterion.
- Both are reported overall, by question type, and for two groups fixed now: the 20 questions that need no stock price, and the 7 that do (questions 7, 8, 9, 10, 12, 13 and 26 in file order). The price questions are run and scored like the others; the agent can only decline their price parts.

**How it is reported.** As a reference, not a benchmark score: the grader differs from the benchmark's, the leaderboard uses a private test set, and 27 questions give a wide interval. The published reference harness was not run; it needs keys for a paid EDGAR API and a web search API.

**Data.** The dataset's page declares no license. (The benchmark's authors also publish an MIT-licensed [harness repository](https://github.com/vals-ai/finance-agent-v2) that holds the same questions, found 2026-12-22; nothing committed here depends on it.) Its files stay in `data/` (not tracked). Committed results hold question numbers, types, the agent's answers and the met / not-met verdicts, but not the question or rubric text.

**Addendum (written after the tools were built, before any question is run).**
- **A fixed date.** The tools see EDGAR as of 2026-03-31. `list_filings` lists nothing filed later, `search_filing` refuses a later filing, and facts filed later are deleted from the store after it is loaded. The system prompt says "Today is March 31, 2026". The latest date any question names is 2026-02-27. With the date fixed, "the most recent filing" means the same thing on a re-run months later.
- **Companies no longer listed.** Five named companies (EA, GTLS, SGEN, SKYT, VSCO) are missing from SEC's current ticker list. Their CIKs are fixed in a table in `tools/edgar_wide.py`, each checked against the company name in SEC's submissions file.
- **The verifier and the critic** check figures against the pages `search_filing` returned and against this run's facts store, as in D-036.
- **The grader** sees the question, the numbered criteria and the answer; the file has no reference answer. It runs at temperature 0, and a reply cut off mid-JSON is asked again with a larger budget, as the answer judge is (D-037). Criteria without a severity count 1.
- **Workers:** 2 questions at a time, as the API throttle allows.

**Second addendum (written after a two-question trial, before the full run).**
- **What the prompt adds.** The entry above says only the tool names change. The instructions (`agent/edgar_tools.py`) also add, beyond naming `list_filings` and `search_filing`: the fixed date; where filings hold what the questions ask for (earnings releases are exhibit 99.1 of 8-Ks with item 2.02, deals are in 8-Ks with items such as 1.01, 7.01 or 8.01, a 10-Q covers one quarter); that the tools hold no stock prices, so the agent says so and answers every other part; and that a citation names the filing and page `search_filing` returned, or the filing, concept, fiscal year and accession of a fact. The analyst prompt's lines on fiscal years, XBRL, the calculator, rounding and declining are kept, apart from the tool names; its line on `read_section` and the earnings-release form is replaced by the line on 8-Ks. The orchestrator, verifier and critic prompts name no tool and are unchanged.
- **What `search_filing` searches.** Not one document, as written above, but a filing's main document together with its press-release (EX-99) and annual-report (EX-13) exhibits, or only the document the agent names. An earnings release is an exhibit of an 8-K whose main document is a cover page.
- **The trial.** Two questions (5 and 6) ran first, with the setup as committed now, to check the tools, the verifier, the critic and the grader end to end: no errors, about $0.61, and nothing changed after it. The trial used the run's own cache, so the full run replays those two answers and grades. Both stopped at the 6-step limit; the summary now counts why each answer stopped.
- **Steps.** For a question split by company, `steps` adds up each worker's steps and the combining agent's, so it can exceed 6; `stopped` is the combining agent's reason.
- **Downloads.** A filing is written to a temporary file and renamed, so with questions and workers running in parallel no thread reads one half-written. The two filing downloaders now share this code; the trial's 11 saved filings were checked complete.

**Results (27 questions, run once on 2026-12-07; graded by `gemini-3.1-pro-preview`).** No setting was changed after the trial or after the run, and no question was run twice. Figures: [`finance_agent/final/summary.json`](../evals/results/finance_agent/final/summary.json). Intervals are 95% bootstrap intervals over questions.

| Questions | n | Score (0–100) | All must-pass |
|---|---|---|---|
| All | 27 | 47.2 [33.5, 60.9] | 9 of 27, 0.33 [0.15, 0.52] |
| Need no stock price | 20 | 52.3 [34.9, 68.9] | 9 of 20, 0.45 [0.25, 0.65] |
| Need a stock price | 7 | 32.8 [20.2, 42.9] | 0 of 7 |

- **By type** (3 questions each, so single cases): General Qualitative 86.7, Adjustments 66.7, Comparables 61.1, General Quantitative 60.0, Precedents 49.8, Disclosure 49.6, Market 37.6, Earnings 13.3, Financial Modeling 0.0.
- **The 6-step limit decides most of it.** 20 of 27 answers stopped at the limit. The 12 questions the orchestrator split by company (6 steps per worker) average 63.2; the 15 answered by one agent (6 steps in all) average 34.4. Finding a filing takes `list_filings`, then one or more `search_filing` calls, where an analyst question was often one `xbrl_facts` query. 14 of the 15 single-agent questions used all 6 steps (the median question made 5 tool calls), and 9 of the 11 misses that need no price are among them. The comparison is descriptive: the two groups differ in question type too.
- **Why the 18 misses missed** (a miss fails at least one must-pass criterion; read from the answer, the grader's reasons and the trace, which is analysis, not scoring):
  - needs a stock price, declined as instructed: 7 (questions 7, 8, 9, 10, 12, 13, 26);
  - no answer, or a one-sentence one, at the step limit: 3 (19, 20, 27);
  - a part declined as not reported, after the steps ran out: 4 (15, 18, 22, 25);
  - a figure that differs from the rubric's, not traced further: 4 (5, 14, 21, 23).
- **Empty answers reached the output.** On 10 questions the forced final turn first came back empty; the retry (D-035) fixed 7. Questions 16, 19 and 20 stayed empty. The critic did not rescue 19 and 20: its reply was cut off at its 8,192-token limit (thinking included), and a cut-off review keeps the answer before it. On question 16 the critic replaced an empty answer with a full one, which met every criterion.
- **Faithfulness:** 255 of 437 figures confirmed (58%), against 93.5% on stress. These answers compute more (multiples, margins, DCF and LBO steps), and a computed figure is never confirmed (D-036). After the run, the check was narrowed so that a failed download or disk read fails the question instead of counting as a filing with no pages; recomputed that way from the full answers, every cited filing loads and the count is unchanged.
- **Cost and time:** $7.73 to generate and $0.47 to grade, so about $29 per 100 questions to generate, against $16 for the final agent on the analyst test. Wall time per question, tools included, 2 questions at a time: median 119 s, 95th percentile 166 s. 0 errors and 0 API retries.
- **Committed answers.** Some answers restate their question. In the committed rows, any run of 40 or more characters an answer copies from its own question is replaced by "[question text]" (14 answers); scores were computed on the full answers, which stay in `data/`.
- **The grader.** Its reasons for the 15 answers scoring under 50 were read against the answers; each names what the answer states or leaves out. It is strict on rounding: on question 26 it failed an exit value of $13,483.51 million against the rubric's $13,483.54 million. There is no second grader, so its leniency or strictness on wording is not measured.

**What it means.**
- The frozen agent is built for questions a filing or two answers. On these, its 6-step limit, chosen on analyst dev (D-035), is the binding constraint for a single agent. A larger limit was not tried: it would be tuned on these 27 questions.
- The product must not show an empty answer. The rule from D-037 (a final answer under 25 characters is no answer) is for step 7, and so is a larger output limit for the critic.
- Price questions need a price source. Without one the agent can at best score their filing parts.
- The leaderboard's figures are accuracy on a private set, with a different grader and with tools for prices and web search, so this score is not placed next to them.

---

## D-039 The product surface: an API over the frozen agent, served from the cache

**Context.** Step 7 of the roadmap: the API, the pages, a replay demo, a load test and the README, with no model calls. The agent is frozen (D-037). **This entry is written before the code.**

**One system.** The API runs the final agent of D-037: the orchestrator, the verifier, the critic, `gemini-3.8-flash`, `xbrl_facts`, `search_filing` and the calculator, 6 steps. The eval runner and the API build it with the same function, so the service cannot drift from what was tested.
- The v2 pipeline is no longer served. On the analyst test it scored 0.934 against the agent's 0.995, and the orchestrator already gives a question about one company to a single agent. Its API replay checks (`evals/results/api/replay_fb_*`) stay as v2 results; tag `v2.0` reproduces them.

**Endpoints.**
- `POST /ask` takes a question.
- `POST /compare` takes tickers, a ratio and a fiscal year, and asks which company had the highest or lowest value.
- `POST /screen` takes tickers, a ratio and two fiscal years, and asks which companies saw the ratio fall.
- `GET /companies`, `GET /metrics` and `GET /examples` list what the service covers. `GET /health` reports the mode.

`/compare` and `/screen` write their question with the same function the analyst set's builder uses, so a structured request with the set's companies and years is the evaluated question, word for word.

**What every answer carries:**
- the answer and a status: answered, declined (the filings don't support it), or no answer;
- page citations, with the page text and a link to the filing on EDGAR;
- XBRL fact citations;
- the calculation steps, re-run from the trace by the calculator, which is deterministic;
- the verifier's result: the figures it sent back during the run, and the figures of the final answer that nothing cited confirms, by the same check;
- the critic's verdict;
- steps, the reason the run stopped, tokens, the estimated cost and the recorded model time;
- the trace.

**No empty answer.** A final answer under 25 characters (the loop's `MIN_ANSWER_CHARS`) is returned with status "no answer", `answerable` false and a fixed message. This is the rule D-038 asked for. It applies to what the API returns. Eval rows and scores are unchanged.

**The critic's output limit is not raised.** The limit is part of the cached request. Raising it would make every critic call a cache miss. The demo could then no longer serve the tested answers, and the service would run an agent no run has measured. The "no answer" status covers the case D-038 found: an empty answer the critic did not fix. A larger limit is the first change for a live version, measured against a rule written then.

**Not built:**
- **`/diff`**: change detection was cut for lack of mechanical gold (D-032).
- **`/brief`**: no brief was ever evaluated, and this step makes no model calls. ROADMAP lists briefs among the first cuts.

Both stay in PRODUCT.md, marked as not built.

**Replay, and the check that the API is the evaluated system.**
- In replay mode the API answers only from the response cache. The demo serves the 196 analyst test questions from the final run's namespace (`answers:analyst_test:agent_verify:r0`, which the final run shares with `agent_verify`, D-037).
- **Pass condition, fixed now:** `api_replay` sends every test question through `POST /ask` in replay mode, and must reproduce the final run's answer text, cited pages and cited facts on all 196. A difference fails the check, and the API is fixed, not the expectation.
- In live mode the same agent runs, its replies are cached under the API's own namespace, and at most `max_concurrency` questions run at a time.

**Later in step 7, in their own changes:**
- the pages (ask, compare, screen) with clickable citations and the trace;
- a load test of the replay service, p50 and p95 at several concurrency levels, and `SCALING.md`;
- the README rewrite and a recorded walkthrough.

**Addendum (2026-12-07, before the API is built or checked): 8 test answers cannot be replayed.**
- **How it was found.** To check that the shared agent setup changed nothing, the analyst test `final` run was replayed offline through the runner. 188 of 196 questions came back identical in answer, citations and every scored field. 8 failed on a cache miss, and they fail the same way on the code before this change.
- **The cause.** Each of the 8 had a model turn that came back empty or cut off, and the cache did not store such turns. The cache was written for single answers, where asking again is the right remedy. The agent instead handles such a turn itself: an empty turn gets the forced final answer, and when a reply is cut off, the answer before it stands. The run's outcome depended on a reply the cache never stored.
  - 7 are questions split by company (`analyst_peer_011`, `_013`, `_021`, `_026`, `analyst_screen_006`, `_009`, `_010`). In each, the combining agent's reply to the verifier gave no usable answer, so its first answer stood (`revised: false` in the trace). The reply was not stored, so it was empty or cut off. It used 1,725 to 3,929 output tokens, thinking included; three came within 200 of the 4,096 limit.
  - In `analyst_screen_003`, the combining agent's fifth turn was empty.
- **The fix, for future runs.** `LLM.chat`, which only the agent uses, now caches every turn, empty and cut-off ones included. The 8 replies were never stored, and they are not reconstructed: the demo serves the other 188 questions.
- **The pass condition, amended before the check runs:**
  - on the 188, `POST /ask` in replay mode must reproduce the answer text, cited pages and cited facts exactly;
  - on the 8, it must return the replay-miss status (503), never a different answer.
- **Other committed agent runs** may have the same gap wherever a turn was empty or cut off. Their results stand as computed live. Only their offline replay is affected.
- **For a live version.** In 7 of the 26 split test questions, the combining agent's reply to the verifier was empty or cut off, so the verifier's flags changed nothing there. Like the critic's limit (D-038), a larger output limit is a change to measure against a rule written then. Here it is left as tested.

**Result (2026-12-07).** The pass condition is met ([`replay_analyst_test_final.json`](../evals/results/api/replay_analyst_test_final.json) in-process, [`replay_analyst_test_final_http.json`](../evals/results/api/replay_analyst_test_final_http.json) against `uvicorn` over HTTP).
- 188 of 196 questions are identical through `POST /ask` in answer text, cited pages and cited facts. The 8 above return 503.
- Replayed, the median response takes about 170 ms, and startup about 2 s. These timings are from one machine. The in-process file was re-run for D-040 after its connection change and now records 54 ms (startup 6.5 s on that run); the match counts are unchanged.
- The shared agent setup changed no eval row. Replayed offline through the runner, the 188 rows match the committed ones in every field, the trace included, except the tools' own wall time.
- `/compare` and `/screen` write all 39 peer and screen questions of the analyst set word for word from their tickers, ratio and years. `GET /examples` gives each test question with the request body that asks it, and a test sends every one.
- The Docker image now carries `evals/datasets`. It was not built here (no Docker on this machine), so `docker compose up` is untested after this change.

**Found while recording the README demo (2026-12-08).** The pages showed most answers wrongly. The agent writes dollar amounts and LaTeX in the same answer, and Streamlit reads `$...$` as a formula: the `$` of "$281,724 million" opened a formula that ran to the next amount, a formula with "MD&A" in it failed to render, and an inline formula holding an escaped `\$` ended there. The pages now show the answer through `display.answer_markdown`: a span between dollar signs stays a formula only when it holds a LaTeX command, every other `$` is shown as a dollar sign, and inside a formula a dollar sign is written as `\text{\textdollar}` and a bare `&` is escaped, except in a formula that opens an environment such as `\begin{aligned}`, where `&` aligns the lines (caught by the pre-push review). Only the page changes; the API returns the text as the agent wrote it, so no replay or eval row changes. Unit tests in `test_display.py` cover each case. No saved check renders every answer in a browser.

**Found in review (2026-12-11).** `/screen` accepted up to 20 companies, but the orchestrator splits at most 12; a longer list went to one 6-step agent, a setup the evaluation never ran. It now accepts at most 12, as `/compare` does, and both pages' company pickers stop at 12; every evaluated screen names 12 or fewer. The pages also failed on an error that was not JSON, such as a plain-text 500; they now show it as an error.

---

## D-040 Load test of the replay service, and what scaling would change

**Context.** D-039 left a load test of the replay service and `SCALING.md` for step 7. In replay mode no model is called, so the test measures the service's own work:
- replaying the agent's turns from the response cache;
- the tools: XBRL queries on the facts store, and filing search over the local indexes;
- the verifier, the critic's recorded turn, and building the response.

Live latency is dominated by the model. It is taken from the final run's recorded model time, not from this test. **This entry is written before the load-test code and before any run.**

**Profile, before this entry.** One replayed answer takes about 170 ms. Profiling 60 of them in-process found where the time goes:
- About 77% is in `facts.sql`, roughly 5 queries per answer at about 25 ms each.
- Of each query, about 19 ms is opening the 27 MB DuckDB file read-only; the query itself takes about 3 ms.
- The verifier looks up each answer's cited facts twice: once in the run, and once in the API's response.

**What is measured.**
- **Server.** `uvicorn filing_analyst.api:app`: one process, as the Dockerfile runs it. Replay mode, on the final run's namespace. Then the same with `--workers 4`, because the replay work is Python on one core per process.
- **Machine.** A laptop: an AMD Ryzen 5 5600H (12 logical cores) under WSL2 with 7.1 GB of memory. The load generator runs on the same machine. Every number here is from this machine.
- **Requests.** The 188 replayable test questions, each sent through the endpoint `GET /examples` gives it (`/ask`, `/compare` or `/screen`), in a fixed shuffled order (seed 0).
- **Load.** A closed loop at concurrency 1, 2, 4, 8, 16 and 32: each of c clients sends its next request when the last one returns. At each level all 188 are sent once, after one warm-up pass that isn't recorded.
- **Reported, per level:** p50, p95, p99 and maximum latency; requests per second; errors; the server's resident memory after the run.

**Pass condition.** At every level, every response must be 200 and identical to the eval's record, by the D-039 check (answer text, cited pages, cited facts). A difference under load is a concurrency bug: it fails the test, and the service is fixed, not the check.

**The one change allowed, with its rule.** Reuse one read-only DuckDB connection per process, and open a cursor for each query, instead of a new connection per query.
- Kept only if:
  - the D-039 replay check stays as it is (188 identical, and the 8 return 503);
  - the test suite passes;
  - the median single-client latency is lower.
- The query, its engine settings (one thread, no external access) and its timeout stay as they are, so the rows an agent sees cannot change.
- The load test is run before and after, and both are reported.
- Nothing else is tuned to the test.

**`SCALING.md`** is written from these numbers and from the final run's records (model time, tokens, cost per question). It covers:
- what one container serves in replay and live;
- what limits live serving;
- what changes for many users, and for all of EDGAR rather than 33 companies.

Anything not measured is marked as an estimate.

**Result (2026-12-07).** Every figure below comes from a saved run in `evals/results/api/`. Besides the latencies, each run records the server's CPU time, its resident memory and how many of its processes were replaced, read from `/proc` over the server's process tree. CPU per request is the server's CPU time divided by all 1,316 requests of a run, warm-up included.

**One process, the way the image runs it: passes.** Every response matched the eval at every level, before and after the change ([`load_one_process_before.json`](../evals/results/api/load_one_process_before.json), [`load_one_process_after.json`](../evals/results/api/load_one_process_after.json)).

| Concurrency | Before: req/s | Before: p50 / p95 ms | After: req/s | After: p50 / p95 ms |
|---|---|---|---|---|
| 1 | 4.6 | 174 / 504 | 13.7 | 49 / 199 |
| 2 | 10.7 | 144 / 416 | 17.0 | 79 / 317 |
| 4 | 14.2 | 220 / 619 | 16.3 | 187 / 554 |
| 8 | 10.3 | 631 / 1,637 | 14.9 | 437 / 995 |
| 16 | 11.2 | 1,189 / 2,300 | 15.5 | 905 / 1,772 |
| 32 | 9.2 | 2,825 / 6,454 | 14.2 | 1,922 / 3,541 |

**The connection change is kept.** It met all three conditions:
- the D-039 replay check is unchanged: 188 identical, and the 8 return 503;
- the suite passes, with new tests for connection reuse, reopening after a rebuild, 16 threads querying at once, and the time limit;
- the single-client median fell from 174 ms to 49 ms. In-process it fell from about 170 ms to 54 ms ([`replay_analyst_test_final.json`](../evals/results/api/replay_analyst_test_final.json)).

Server CPU per request fell from 285 ms to 195 ms. Throughput rose to between 14 and 17 requests a second, and levels off there: past 2 clients only latency grows. Resident memory rose from 1.37 GB to 1.65 GB, because the open connection keeps DuckDB's buffers.

**Where the ceiling comes from.**
- **Not the load generator.** It used 4.9 CPU-seconds over the whole after-run.
- **More than one thread is busy.** The server used 195 ms of CPU per request against a 49 ms single-client median. NumPy's OpenBLAS starts a thread per core for each vector search. With `OPENBLAS_NUM_THREADS=1` ([`load_one_process_openblas1.json`](../evals/results/api/load_one_process_openblas1.json)), CPU per request fell to 99 ms. That run passed, with the same latency (median 51 ms at one client, 2.10 s at 32) and the same throughput (13 to 17 requests a second).
- **What is left is Python, one thread at a time.** At 14 to 17 requests a second, that is about 60 to 70 ms of work per request.
- **The OpenBLAS setting is not applied:** this entry allowed one change. `SCALING.md` lists it.

**Four workers: fails.** Two of nine runs passed. The OpenBLAS and 60-second runs are diagnostics added after the plan; nothing they test ships.

| Run | Setting | Failed requests | Workers replaced | Result |
|---|---|---|---|---|
| [`before_1`](../evals/results/api/load_four_workers_before_1.json) | defaults | 12 | not recorded¹ | fail |
| [`before_2`](../evals/results/api/load_four_workers_before_2.json) | defaults | 0 | 0 | pass |
| [`after_1`](../evals/results/api/load_four_workers_after_1.json) | defaults | 3 | not recorded¹ | fail |
| [`after_2`](../evals/results/api/load_four_workers_after_2.json) | defaults | 8 | 1 | fail |
| [`after_3`](../evals/results/api/load_four_workers_after_3.json) | defaults | 0 | 0 | pass |
| [`openblas1_1`](../evals/results/api/load_four_workers_openblas1_1.json) | `OPENBLAS_NUM_THREADS=1` | 5 | 1 | fail |
| [`openblas1_2`](../evals/results/api/load_four_workers_openblas1_2.json) | `OPENBLAS_NUM_THREADS=1` | 3 | 1 | fail |
| [`healthcheck60_1`](../evals/results/api/load_four_workers_healthcheck60_1.json) | 60 s health check | 1 | 0 | fail |
| [`healthcheck60_2`](../evals/results/api/load_four_workers_healthcheck60_2.json) | 60 s health check | 12 | 0 | fail |

¹ Run with an earlier version of the script, which recorded latencies and memory only.

- **With uvicorn's default 5-second health check,** failed requests lost their connection (`RemoteProtocolError`, and one `ReadError`). Each failed run that records it had one worker replaced: the supervisor kills a worker that misses its health check, and that drops the requests it had in flight.
- **With the check raised to 60 s,** no worker was replaced, and both runs still failed. A worker stalled for longer than a facts query's 10-second limit.
  - **5 requests returned 500.** The time-out was raised in the verifier's fact look-up (`faithfulness.fact_values`): 3 times in the agent loop's verifier check, and 2 times while the response was being built. Neither path catches it ([the server's tracebacks](../evals/results/api/load_four_workers_healthcheck60_errors.txt)).
  - **4 returned 503, a replay miss.** The likely path is the same time-out inside the agent: the loop hands a tool's error to the model, so the next turn's cache key differs. The agent's tool errors aren't logged, so this is not confirmed.
  - **4 lost their connection** (`ReadError`).
  - At 32 clients, p99 latency reached 25 s.
- **Stalls show at low load too.** At 4 clients, single requests took 4.0 to 5.7 s in runs whose median was under 130 ms (`after_2`, `after_3`, `openblas1_1`).
- **Not the cause:** OpenBLAS's threads. With one thread, both runs failed.
- **The cause of the stalls is not found.**
- **No gain over one process can be claimed on this machine.** Throughput with four workers varied between runs: at 32 clients, from 5 to 27 requests a second. The workers held 3.7 to 5.0 GB resident, against 1.6 GB for one process, on a 7.1 GB machine.
- **The service is fixed by not shipping workers.** The image and the compose stack already run one process. A deployment scales by adding containers until the stall is understood.

**Found, not fixed.** A facts query that times out in the verifier's look-up returns a 500, not an answer with that figure marked unconfirmed. It happens at both call sites: the agent loop's verifier check, and building the response. This entry allowed one change, so `SCALING.md` lists the fix. Fixed in D-041.

**What `SCALING.md` takes from the final run's records (196 analyst test questions):**
- **Model time:** median 45 s, p95 174 s, max 396 s.
- **Tokens:** median 43k in and 2.3k out; mean 79k and 4.3k.
- **Model calls:** median 8 per question, p95 26.
- **Estimated cost:** $0.16 per question on average, and $1.39 for a screen question.

Live, the model sets the pace, not the container.

---

## D-041 A facts look-up that times out in the verifier leaves the figure unconfirmed

**Context.** D-040 found that a facts query past its 10-second limit in the verifier's look-up (`faithfulness.fact_values`) raises `TimeoutError`, and nothing catches it. Under load with four workers it happened at both call sites: the agent loop's verifier check, and building the response. Either way the API returned 500 ([the server's tracebacks](../evals/results/api/load_four_workers_healthcheck60_errors.txt)). **This entry is written before the code.**

**The rule.**
- In the verifier, a cited fact whose look-up times out gives no values, as if the fact were not found. A figure it would have confirmed is unconfirmed, unless a cited page confirms it.
- This holds at both call sites. The response is a 200, with that figure in `verifier.unconfirmed`.
- Each time-out is logged as a warning, without the question.
- Only `TimeoutError` is caught. Any other failed look-up still raises.
- The faithfulness metric (`score_run`) still raises on a time-out. A score must not drop because a query was slow; the scoring is run again instead.

**What it changes in the agent loop.** The loop sends the verifier's unconfirmed figures back to the model as a note (D-036). A figure left unconfirmed by a time-out goes into that note like any other. So:
- Live, the model gets the verifier's one extra final-answer turn.
- In replay, that note is not in the recorded run, so the next turn's cache key differs and the API returns the replay miss's 503, not a 500. If a cited page confirms the figure, the note is unchanged and the replay matches.
- No recorded run had a time-out: no answer row and no API record contains one; only the D-040 server log does. A run without a time-out takes the same path as before, so no eval row and no replayed answer can change.

**Kept only if:**
- the D-039 replay check is unchanged: 188 identical, and the 8 return 503;
- the suite passes, with tests that make `facts.sql` raise `TimeoutError` at each call site and get a 200 with the figure unconfirmed.

**Result (2026-12-07). Kept: both conditions hold.**
- The D-039 replay check is unchanged: 188 identical, and the 8 return 503. Every replayed answer's log line (status, steps, citations, facts, unconfirmed figures) is identical before and after the change.
- The suite passes. New tests make `facts.sql` raise `TimeoutError`:
  - while the response is built: a 200, the figure in `verifier.unconfirmed`, and the warning logged;
  - in the agent loop, with a scripted model: a 200, the figure sent back once and still unconfirmed;
  - in the metric: `fact_values` and `score_row` still raise, and a look-up that fails any other way still raises in the verifier.
- The change is one function, `faithfulness.verifier_fact_values`, used by both call sites. The Finance Agent Benchmark's verifier (D-038) is left as it is: its look-up also scores the answer.
- Not measured: the four-worker load test was not run again. Its 500s came from this path, but its stalls and dropped connections have another cause, still not found (D-040).

**Follow-up: a time-out is recorded in the eval row (2026-12-07).** The eval runner's verifier (`answers.verifier`) is the same check as the API's, so a time-out in a future eval run would also send a figure back to the model. That answer row would then hold an answer shaped by a slow query, and nothing in the row would show it. **Written before the code.**
- The runner's verifier lists each cited fact whose look-up timed out. When the list is not empty, the answer row gets `verifier_timeouts` with those facts. Otherwise the row has no such field, so no recorded row changes.
- Nothing else changes: the check's result, the note to the model and the trace stay as they are.
- Kept only if the D-039 replay check is unchanged (188 identical, 8 return 503) and a test gets `verifier_timeouts` in a row from a time-out in the agent loop.

**Result of the follow-up (2026-12-07). Kept: both conditions hold.** The D-039 replay check is unchanged: 188 identical, and the 8 return 503. A new test makes `facts.sql` time out in an eval run: the figure goes back to the model as before, and the row gets `verifier_timeouts` with the fact; with the look-up working, the row has no such field. The runner's check is now a `Verifier` object that keeps the list; the API's checks are unchanged.

## D-042 A replay bundle, so anyone can run the demo without the author's data

**Context.** Replay mode (D-039) needs the analyst corpus, its search indexes, the XBRL facts store and the response cache under `data/`. None of it is in the repository: the author's `data/` holds about 7 GB, 1.3 GB of it the response cache of every run. So the README's `docker compose up` worked only on the author's machine. Someone else had to fetch the filings from EDGAR, rebuild the indexes and the facts store, and could still not replay an answer without the cache. **This entry is written before the code.**

**The rule.**
- The bundle holds what a replay of the 196 analyst test answers reads, found by running that replay and recording what it reads, not by a list kept by hand:
  - every file it opens under `data/`;
  - the facts store (`facts.duckdb`), which DuckDB opens outside Python;
  - the analyst corpus's filings, which startup lists and the filing resolver checks exist without reading;
  - only the response-cache entries the replay hits, copied into a new cache file.
- It contains only public SEC data (filings, XBRL company facts, the indexes built from them) and model responses. No question or rubric of the Finance Agent Benchmark, which has no license.
- A manifest records each file's size and SHA-256 and the commit the bundle was built at. The fetch command checks the archive's SHA-256 before it extracts anything, and refuses an archive member whose path would land outside `data/`.
- No code the API or the agent runs changes.

**Kept only if:**
- extracted into an empty data directory, with nothing else from the author's `data/`, the D-039 replay check gives 188 identical and 8 returning 503;
- the archive is under 2 GB, GitHub's limit for a release file;
- the compose stack, run over the extracted bundle, passes the same check through HTTP, if Docker is available on the machine that builds it. If it isn't, that is written here as not checked.

**Result: kept.**
- The replay opened or listed 1,172 files under `data/`, the facts store included, and hit 2,662 cache entries. With the copied cache, the bundle is 1,173 files: 956 MB unpacked, out of about 7 GB. The cache copy is 5.3 MB, out of 1.3 GB.
- The archive is 181 MB compressed, well under 2 GB. Its SHA-256 and URL are in [`evals/replay_bundle.json`](../evals/replay_bundle.json), and it was built at commit `dc2fe68`.
- Extracted into an empty scratch directory, with the worktree's `data/` removed so that nothing could fall back to it, the replay check gives 188 identical and 8 returning 503 ([`replay_analyst_test_final_bundle.json`](../evals/results/api/replay_analyst_test_final_bundle.json)). This is the run the rule names; nothing was tuned.
- From the same directory, each of the 188 examples the API lists, sent to its own endpoint, returns 200 with the answer, cited pages and cited facts of the eval record: 170 to `/ask`, 15 to `/compare` and 3 to `/screen`. The first run of this check was not saved; it was run again as the D-040 load test at one client, over a uvicorn server on a fresh extract of the archive (checksum checked by the bundle's own `extract`): 188 requests, no error, no difference ([`load_replay_bundle.json`](../evals/results/api/load_replay_bundle.json)).
- **Compose: checked later the same day,** once Docker Desktop's WSL integration was on. The check ran from a fresh clone of main (`361e054`) from GitHub, with no `data/`:
  - `fetch` from the release, then `verify`: all 1,173 files match, none missing or unlisted ([`bundle_verify_compose_fresh_clone.json`](../evals/results/api/bundle_verify_compose_fresh_clone.json));
  - `docker compose up --build --wait`, which returns once the API passes its health check and the UI container is running; the two checks below ran against the stack's API at `localhost:8000`. The Streamlit page itself has no saved check;
  - the replay check through HTTP: 188 identical and 8 returning 503 ([`replay_analyst_test_final_http_compose_bundle.json`](../evals/results/api/replay_analyst_test_final_http_compose_bundle.json));
  - each of the 188 listed examples, sent to its own endpoint at one client, returns its eval answer, with no error ([`load_compose_bundle.json`](../evals/results/api/load_compose_bundle.json)).

  So all three conditions of the rule are met.

The archive goes on the GitHub release `replay-bundle-1`. `python -m filing_analyst.evals.replay_bundle fetch` downloads it, checks its SHA-256, and extracts it into `data/`. The download from the release was then checked, with no `data/` to fall back to. That check found two faults in `fetch`, listed below. After they were fixed, `fetch` was run again from the release into an empty directory: it extracted 1,174 files, the manifest and the 1,173 it lists. `replay_bundle verify` then found all 1,173 matching their SHA-256, none missing and none unlisted ([`bundle_verify_fetched.json`](../evals/results/api/bundle_verify_fetched.json)). The replay check from that directory gives 188 identical and 8 returning 503 ([`replay_analyst_test_final_fetched.json`](../evals/results/api/replay_analyst_test_final_fetched.json)). After the replay, 1,172 still match, and the cache file differs ([`bundle_verify_fetched_after_replay.json`](../evals/results/api/bundle_verify_fetched_after_replay.json)). The response cache opens in SQLite's WAL journal mode (`cache.py`), which SQLite records in the file itself. So a bundle that has been used no longer matches the manifest there, and `verify` belongs straight after `fetch`.

The two faults in `fetch`, both fixed with tests:
- a refused or failed download left the 181 MB `.part` file in the data directory. It is now removed whatever happens;
- a second `fetch` downloaded the whole archive before refusing to overwrite. It now refuses before downloading when the bundle's manifest is already there.

## D-043 Decline precision: how often a decline is right, by the status the API shows and by the judge

**Context.** PRODUCT.md lists decline precision among what every run reports: declines on unanswerable questions against declines on answerable ones. No run has reported it. Each saved answer row holds what it needs: the question type, the judge's label (correct, incorrect or declined), the answer text, and the agent's `answerable` flag, which the API turns into the status "declined" (D-039).

**What was seen before this entry was written.** The search for those fields went through the 9 unanswerable questions of the final run on the analyst test split (`analyst_test/final`). All 9 answers say the figure is not reported and were judged correct, but only 1 has `answerable` false: the agent set the flag itself, and the critic revised none of them. So the status the API shows and what the answer says can disagree. The definitions below were written after seeing that, and they are fixed before anything else is computed.

**The measure.**
- **Unanswerable** questions are those of type `analyst-unanswerable`: their gold answer is "Not reported". Every other question is **answerable**, false-premise questions included, since their gold corrects the premise and gives the figure.
- Two signals for "the answer declines", reported side by side:
  - **status decline:** the status the API would show is "declined", computed by `api.status_of` from the answer text and the `answerable` flag. An answer the API would show as "no answer" (under 25 characters) is counted on its own line, not as a decline;
  - **judged decline:** on an unanswerable question, the judge's label is correct or declined (a correct answer matches "Not reported"); on an answerable question, the label is declined. Rows that are unjudged or errors are counted apart.
- For each signal, per run: the declines on unanswerable and on answerable questions, as counts out of each group. **Decline precision** is the declines on unanswerable questions divided by all declines, and **decline recall** is the declines on unanswerable questions divided by the unanswerable questions. Precision is left empty when there are no declines.
- Counts are reported as they are, with no interval: the test split has 9 unanswerable questions.
- It is computed for every saved run on the analyst set (dev, stress and test) by one command that writes `evals/results/declines/analyst.json`. The results cited in the docs are the four test-split runs: the final agent, the agent before the orchestrator (`agent_verify`), the retrieval pipeline and the oracle.

**What follows from it.** No model call is made, and no code the agent or the API runs changes. If the two signals disagree on the final run, that is written in this entry, in README and in PRODUCT.md as a gap in the status the API shows, with the counts. Fixing it would change the agent's prompt or the API's contract, so it would be a decision of its own, with its own rule.

**Result** ([`evals/results/declines/analyst.json`](../evals/results/declines/analyst.json)), on the analyst test split (9 unanswerable, 187 answerable):

| Run | Judged: declines on unanswerable / on answerable | Judged precision, recall | Status: declines on unanswerable / on answerable | Status precision, recall |
|---|---|---|---|---|
| Final agent | 9 / 0 | 1.00, 1.00 | 1 / 0 | 1.00, 0.11 |
| Agent before the orchestrator (`agent_verify`) | 9 / 1 | 0.90, 1.00 | 1 / 0 | 1.00, 0.11 |
| Retrieval pipeline (`rag_w4000`) | 9 / 11 | 0.45, 1.00 | 9 / 13 | 0.41, 1.00 |
| Oracle (gold pages) | 9 / 1 | 0.90, 1.00 | 8 / 1 | 0.89, 0.89 |

- **What the answers say.** The final agent declines every unanswerable question and no answerable one. The retrieval pipeline declines all 9 too, but also 11 answerable ones, 6 screens and 5 peer comparisons, the questions spanning several companies (D-037). Fewer than half of its declines are right.
- **What the API shows.** The two signals disagree on the final run, so this is a gap in the status the API shows. 8 of the 9 unanswerable answers say the figure is not reported, but carry `answerable` true and would show the status "answered". The agent's tool asks for false "if the filings do not contain what is needed", and the agent appears to read "the filing has no such line" as what was needed. All 8 ask for a line the 10-K doesn't report (operating income, gross margin, inventory turnover), and each answer says the line is absent. The two single-call setups, the pipeline and the oracle, set the flag on 9 and 8 of the 9.
- **Why the dev runs didn't show it.** On the dev split the final setup (`orchestrator_critic_checked`) flagged all 5 unanswerable questions. Across the agent runs on dev, the status recall ranges from 0.4 to 1.0 on the same 5 questions.
- The 2 answers of `agent_verify` that the API would show as "no answer" (an empty one and "dummy") are the two peer questions where the single agent reached its step limit (D-037).

Not fixed here, as the rule says. A fix would change the agent's prompt, and so every cached answer, or derive the status from the answer text, which changes the API's contract; either needs its own rule. Until then, README and PRODUCT.md say that the status "declined" is shown for 1 of the 9 test answers that decline.

**Update (D-045).** Reading the status from the answer's first sentence was tried with a rule written first. It caught 7 of the 9 on test and marked one correct answer declined, so it failed and is not used; the status is still the flag alone.

---

## D-044 The analyst set's numeric gold is a row the agent's own tool serves

**Context.** A review of the project on 2026-12-08 asked what the analyst test score of 0.995 (D-037) measures. The numeric gold is built from SEC's company facts (D-032), and `xbrl_facts` serves the same snapshot, with fiscal-year labels computed by the same rule and a `metrics` table holding the same concept lists the gold builder tries (`tools/facts.py`, `datasets/analyst_questions.py`). D-033 recorded that the store was loaded "from the same company-facts snapshot their gold came from", as a check that it was right. It was never written down as a limit on what the score shows. So on a numeric question the agent can find the very row the gold came from, and an error shared by the gold and the store would not show as a miss.

**What was seen before this entry was written.** A first look at the final run's traces (`analyst_test/final`) found no query on the `metrics` table, and found that the store also holds each company's latest 10-Q. An earnings-release question's gold is that 10-Q's value (D-032), and the question is meant to test the gap before the 10-Q is filed, when the release is the only source. A Procter & Gamble release answer cites the 10-Q's XBRL row. The measure below was written after that look and run once.

**The measure** (`python -m filing_analyst.evals.gold_exposure`, no model call):
- Every `xbrl_facts` query in a saved answer's trace, workers' included, is run again on the facts store. The store is read-only and runs on one thread, so a query returns the rows it returned in the run. A result the model got cut, or an error, counts as returning nothing.
- A gold input is **returned** when a returned row holds its accession and its value, and its **value is returned** when a row holds the value under any accession: many queries select no accession column, and a later 10-K repeats a year as a comparative. For a release question, the gold's accession is the 10-Q's. Values must match exactly; XBRL values are exact.
- Each run's accuracy is split by where the gold comes from: an XBRL row (single, trend, ratio, peer, screen, release), the absence or direction of XBRL values (unanswerable, false premise), or filing text (narrative).

**Result** ([`evals/results/gold_exposure/analyst_test.json`](../evals/results/gold_exposure/analyst_test.json)), the final agent on the 196 test questions:

| Gold from | Questions | Agent queried `xbrl_facts` | Every gold value returned (exact row) |
|---|---|---|---|
| single | 44 | 44 | 44 (43) |
| trend | 22 | 22 | 22 (22) |
| ratio | 43 | 43 | 42 (36) |
| peer | 19 | 19 | 19 (18) |
| screen | 7 | 7 | 6 (4) |
| earnings release | 21 | 21 | 12 (7) |
| unanswerable, false premise | 20 | 20 | (no gold row) |
| narrative | 20 | 16 | (no gold row) |

- **On 145 of the 156 questions whose gold is an XBRL row, the agent's own queries returned every value the gold was built from.** 549 queries were re-run; 21 failed or were cut. No answer queried the `metrics` table: the concept lists reached the agent only through the rows themselves.
- **12 of the 21 release answers saw the 10-Q's value for the quarter.** The 5 counted by value only are the 10-Q's rows, from queries that selected no accession. So the release questions test reading a release in only 9 of 21 answers; in the rest the later filing was in the tool.
- **The 11 questions without every gold value returned were all answered correctly,** from `search_filing` passages or from the release text.
- **Accuracy by where the gold comes from:**

| Run | XBRL row (156) | XBRL absence or direction (20) | Text (20) |
|---|---|---|---|
| Final agent | 155 (0.994) | 20 | 20 |
| Single agent with verifier (`agent_verify`) | 153 (0.981) | 20 | 20 |
| Oracle (gold pages) | 152 (0.974) | 20 | 20 |
| v2 pipeline (`rag_w4000`) | 143 (0.917) | 20 | 20 |

**What follows.**
- The gain over the pipeline is entirely on questions whose gold is an XBRL row, the peer and screen questions over several companies (D-037). The pipeline reads filing text only; the agent reads the table the gold was built from. So the comparison measures the system with that table against the system without it, which is the design (PRODUCT.md), but not reading skill. On the 40 questions with text or absence gold, both score 40 of 40: those are saturated too.
- 0.995 shows that the agent finds and combines the right rows, across companies, years and fiscal calendars, and cites them. It does not show that it would get the figure from the filing text alone, and an error that the gold and the store share cannot show as a miss. Where the agents did depart from the gold's concept, on EOG's capital expenditures (D-037), it was the gold that was wrong, and that miss is how the error was found.
- The outside reference, the Finance Agent Benchmark (47.2 of 100, D-038), has rubrics written by people, and its tools see EDGAR as of a fixed date, with later XBRL facts deleted from its store. It is the better measure of how the agent does on questions it was not built around.
- Nothing the agent or the API runs changes, and no published number moves. README, DATA_AND_EVAL and PRODUCT now state the limit next to the score.

**What would remove it.** For release questions, a facts store as of each release's filing date, which the benchmark extension already builds (D-038). For the rest, a set whose gold comes from somewhere the tools don't read: figures that are in the filing text but not tagged in XBRL, such as segment and non-GAAP figures, or questions written by people. Either is a new test set and a new run, not a change to this one.

---

## D-045 A "declined" status read from the answer's first sentence: tried, not kept

**Context.** D-043 found that the status the API shows comes only from the agent's `answerable` flag, and that the final agent set it false on 1 of the 9 unanswerable test questions, though all 9 answers say the figure is not reported. So a visitor opening one of those examples sees "answered" with no warning. D-043 named two ways to fix it: change the agent's prompt, which changes every cached turn and needs a new test run, or derive the status from the answer text, which changes only the API. This entry takes the second, since it needs no model call and leaves every recorded answer as it is.

**What was seen before this entry was written.** The 9 unanswerable answers of the final test run, read for D-043: each opens with a sentence of the form "X does not report a line item for Y". The rule was then built on the development rows only: every agent run on analyst dev (17 runs, 85 answers to unanswerable questions) and on stress (8 runs, no unanswerable questions). No test row has been scored with it.

**The rule** (`api.declines_in_text`). The final-answer tool asks for "the direct answer first", so the rule reads the answer's first sentence (markdown removed; a period after Inc, Co, Corp, Ltd, U.S, No or vs does not end it). The answer declines when that sentence:
- says the figure is absent: "does not report / disclose / present / carry", "not reported / disclosed / applicable / meaningful" (also "not a meaningful ..."), "cannot be calculated / computed / determined / derived", or "(N/A)";
- states no figure: no dollar amount, percentage, or number with million, billion or thousand;
- does not turn to an answer: no " but " in it, and the next sentence does not open with however, but, that said or instead.

The status is "declined" when the flag is false or the rule says the answer declines; under 25 characters it is still "no answer" (D-039), and otherwise "answered". The response's `answerable` is true only when the status is "answered".

**On the development rows.** Status recall on unanswerable questions: 84 of 85, against 69 of 85 from the flag alone. The one miss opens with context ("Wells Fargo & Company is a financial institution and bank holding company.") and states the absence in its second sentence. On the 2,095 answerable rows the rule fires 3 times, and no answer the judge counted correct is among them: 2 were judged declines and 1 incorrect (a combiner that said a company's report was missing). Widening "not meaningful" to "not a meaningful" was the one change made after the first pass; it caught 5 answers of one question.

**Keep rule, for the one run on the test split** (`python -m filing_analyst.evals.declines`, no model call). The API uses the rule if, on the final agent's 196 test rows:
- status recall on the 9 unanswerable questions is at least 8 of 9; and
- no answerable answer that the judge counted correct gets the status "declined".

If either fails, the rule is not used, the API keeps the flag, and the result is recorded here. The rule is not tuned on test rows either way.

**What else changes.** `evals/results/declines/analyst.json` keeps D-043's flag-only counts under `flag`, and `status` becomes the status the API shows. The replay check (`api_replay`) derives the expected status with the same function, so the recorded answers and citations it compares are unchanged.

**Result: not kept** ([`declines/text_rule_d045.json`](../evals/results/declines/text_rule_d045.json), the scoring at commit `136ac11`; the development counts and the test rows it gets wrong are in [`text_rule_d045_detail.json`](../evals/results/declines/text_rule_d045_detail.json)). On the final agent's test rows:

| | Flag alone (the API) | Flag or first sentence | Keep rule |
|---|---|---|---|
| Unanswerable answers shown as declined | 1 of 9 | 7 of 9 | at least 8 of 9 |
| Answerable answers shown as declined | 0 | 1, judged correct | no correct one |

Both conditions fail:
- `analyst_unanswerable_001` (Oracle) and `_005` (Johnson & Johnson) state the absence, then go on: "Instead, Oracle reports operating expenses by function ...". The rule takes a next sentence opening with "instead" as a turn to an answer.
- `analyst_ratio_020` (Apple's free cash flow) opens "Apple does not report a non-GAAP figure labeled free cash flow on the face of its financial statements.", then computes it, as the question asks.

So whether an answer that opens "X does not report Y" goes on to give Y is decided by meaning, and the dev rows did not hold the cases that show it. Changing the rule to fit these three rows is what the keep rule forbids.

**What stays.** The API's status is the flag alone, as D-043 measured it, and `evals/results/declines/analyst.json` is unchanged. The rule and how it did are in [`experiments/text_decline_status/`](../experiments/text_decline_status/README.md). The gap D-043 describes is still open. The next attempt is a change to the model's side: a separate field in `final_answer` that says the filings don't contain the figure asked for, or a classifier call over the question and answer. Either changes the recorded turns, so it needs a dev run and its own test run, and replay would serve only the answers that run recorded.

---

## D-046 How often the figure check confirms by chance, and figures too round to check

**Context.** The verifier (D-036) and the faithfulness metric share one check: a figure is confirmed when a cited page prints a number equal to it at the precision it is written with, read as units, thousands, millions or billions, or a cited XBRL fact holds it. A review on 2026-12-08 asked how often that confirms a figure by chance. A page prints dozens of numbers, so "$5 billion" (any number from 4.5 to 5.5 billion) is matched by an "Item 5", and "$11 million" by "10,504" in thousands. No run had measured it.

**What was seen before this entry was written.** A first look at five dev and stress runs, then the control below on all 25 analyst dev and stress runs ([`control_dev.json`](../evals/results/faithfulness/control_dev.json)). Years, the first suspect, caused none of the chance matches seen. Precision did:

| Figures, 25 dev and stress runs | Confirmed by the citations of an answer about other companies |
|---|---|
| Written to 3 or more significant digits | 226 of 23,466 (0.96%) |
| Written to 1 or 2 ("$11 million", "$5.0 billion") | 196 of 484 (40.5%) |

No test row has been checked this way.

**The negative control** (`python -m filing_analyst.evals.chance_control`, no model call). Each answer's figures are checked against the citations of another answer in the same run, the one that shares the fewest companies with it, drawn with a fixed seed. Pages and facts about other companies hold none of the answer's figures, so what they confirm is chance.

**The change.**
- A figure written to fewer than 3 significant digits is **too round to check** by this method. The metric (`faithfulness.score_run`) adds the share over the checkable figures (`checkable_share`) and counts the round ones apart, beside the share over all figures, which stays as it was. Every committed faithfulness number is kept.
- The API's verifier result lists such figures in a new field, `too_round`, and the page says so.
- The verifier inside the agent loop is unchanged. It still sends back every unconfirmed figure, round or not, as in the runs that were recorded: changing it would change the agent's turns and every cached answer after them.

**On the development runs, no decision moves** (the rebuilt [`stress.json`](../evals/results/faithfulness/stress.json), [`critic.json`](../evals/results/faithfulness/critic.json), [`critic_checked.json`](../evals/results/faithfulness/critic_checked.json) and [`plan.json`](../evals/results/faithfulness/plan.json); their old fields are unchanged, and `orchestrator.json` is kept as it was, with the FinanceBench share D-036 corrected):
- The verifier's keep rule on stress (D-036) holds as it was: the 6-step agent and `agent_verify` state no round figure, so their shares are 84.5% and 93.5% either way, and the 12-step agent's checkable share is 90.6%.
- Analyst dev answers state 36 to 42 round figures per run, and the shares move by less than 0.1 point.
- FinanceBench dev answers state more (41 to 52 per run, every one confirmed), so the checkable share is about 1.4 points lower there: 86.2% against 87.6% for the orchestrator.

**Keep rule, for the one check on the test split.** The control and the faithfulness report are run once on the four test runs (final, `agent_verify`, oracle, `rag_w4000`). If the control confirms at most 2% of the checkable figures there, the docs report the checkable share as the faithfulness figure, next to the share over all figures. If it is higher, 3 digits is not enough, the share over all figures stays the figure with this entry's caveat, and the cause is looked for before anything else changes. The threshold is not tuned on test rows either way.

**Result: the checkable share is the faithfulness figure** ([`control_test.json`](../evals/results/faithfulness/control_test.json), [`analyst_test.json`](../evals/results/faithfulness/analyst_test.json), run once at commit `01b0656`). On the four test runs the control confirms 15 of 4,394 checkable figures (0.34%, under the 2% bar) and 60 of 186 round ones (32%).

| Test run | Share over all figures (D-037) | Checkable share | Round figures stated (confirmed) |
|---|---|---|---|
| Final agent | 90.2% (1,475 of 1,635) | 90.0% (1,418 of 1,576) | 59 (57) |
| Single agent with verifier | 92.0% (1,570 of 1,706) | 91.9% (1,515 of 1,649) | 57 (55) |
| Oracle | 88.9% (534 of 601) | 88.8% (517 of 582) | 19 (17) |

- **The published shares were not inflated by much:** 0.2 points at most on test. Chance matters for the few round figures, and an answer states about 0.3 of them on average.
- **The figure check itself is sound for precise figures:** against citations about other companies, fewer than 1 in 200 checkable test figures confirm.
- D-037's table keeps its column, over all figures, as run. DATA_AND_EVAL describes the metric with the checkable share, and the API marks round figures as too round to check.

## D-047 The exact numeric scorer misread full dollar amounts and stated decreases

**Context.** An independent review on 2026-12-09 compared the exact numeric scorer (D-022) with the judge on the analyst test. On the final agent they disagreed on 9 of the 137 answers the scorer parsed, and in most of them the judge was right:
- **Full dollar amounts.** The agent often writes a figure in dollars, "$17,152,000,000". A "$" amount with no scale word was read as millions, so this scored 17,152,000,000 million against a gold of 17,152.
- **Decreases written as a size.** "Decreased by 72.0%" scored as +72.0 against a gold of -72.0%. So did "negative $15,656 million".

The EDGAR numeric answers (D-022) state millions with a scale word and never hit either case, which is why the 96 of 96 agreement there did not show it.

**The change** ([`evals/numeric.py`](../src/filing_analyst/evals/numeric.py)):
- A "$" amount with no scale word and seven or more digits before the decimal point is whole dollars. Read as millions it would be over $1 trillion; the largest gold value in any set is $713,163 million. Shorter bare amounts are still millions, as filing tables print them.
- "negative" right before a number makes it negative, for any unit.
- A percentage is negative when a decrease is stated just before it: "decreased by 4.5%", "fell 4.5%", "down 4.5%", or through the money amount of the same change, "decreased by $3,195 million, or approximately 5.6%". "Decreased to 4.5%" is a level and stays positive, and money amounts never take a sign from these words.
- Unchanged: the first number in the answer's unit is its answer, and the tolerances.

**Rescoring** (`python -m filing_analyst.evals.rescore_numeric`, no model call): the scorer reads only an answer's text, so every committed run was scored again, its summary rebuilt from its rows, and every comparison that names a changed run rebuilt. 92 labels changed in 23 analyst runs, all from incorrect to correct, and the judge had marked every one of them correct. No other field of any row moved. What changed, by run and comparison: [`numeric_rescore.json`](../evals/results/numeric_rescore.json).

| Analyst test (141 numeric questions) | Exact numeric score, before | After | Judge agrees with the scorer, before | After |
|---|---|---|---|---|
| v2 pipeline | 0.887 | 0.922 | 0.920 | 0.956 |
| Oracle | 0.915 | 0.950 | 0.942 | 0.978 |
| Single agent with verifier | 0.901 | 0.950 | 0.934 | 0.985 |
| Final agent | 0.901 | 0.950 | 0.934 | 0.985 |

- **No decision moves.** Only D-026's keep rule uses the scorer, through EDGAR numeric runs, and no EDGAR label changed. The agent rules (D-035, D-036) count the judge, and the six rebuilt comparisons are descriptive ones with no keep decision. Stress labels did not change.
- **On dev, the `xbrl_only` arm moved most** (0.667 to 0.917): its answers copy XBRL values, which are whole dollars.
- **The scorer is now a better check on the judge.** On the final agent the two disagree on 2 of 137 parsed answers, and both disagreements are limits of the first-number rule, not of the judge: `analyst_ratio_020` states its inputs before the result, and `analyst_release_004` leads with income available to common shareholders, then gives the gold net income. On the other runs, the remaining disagreements also include answers that hedge between two values ("6.3% (or 4.2% if ...)"). The scorer marks these wrong and the judge accepts them.

**Found while rebuilding.**
- [`compare/agent_tools_run1.json`](../evals/results/compare/agent_tools_run1.json) named its runs `analyst_dev_agent/...`. Those runs moved to `analyst_dev_agent_run1/` when the re-run took their place (D-035), so the report pointed at the wrong files. The names are corrected; rebuilt from the `run1` runs, its judge counts are identical to what was committed.
- **Rebuilt since (2026-12-11):** [`compare/abbrev.json`](../evals/results/compare/abbrev.json) and [`compare/fy_note.json`](../evals/results/compare/fy_note.json) paired 50 FinanceBench dev questions where their runs give 51. They predated a later fill of those runs. Rebuilt with the commands in D-026, they pair all 51, with the same decisions.

## D-048 What the verifier and the critic guarantee, measured on the test run

**Context.** The independent review of 2026-12-09 found that the docs promised more than the code does. PRODUCT said "a figure that fails is corrected or removed", and the README said "a program checks each figure before the answer is returned" and that "a revision is verified too". What the code does:
- **The verifier** ([`agent/loop.py`](../src/filing_analyst/agent/loop.py)) sends the unconfirmed amounts back to the model once. The reply replaces the answer only if it is an answer with a number in it. Either way, the result is returned without a second check.
- **The critic** ([`agent/critic.py`](../src/filing_analyst/agent/critic.py)) has its revision checked the same way. If the second reply doesn't revise, the first revision ships even though the check flagged it.
- **The check reads amounts only:** "$", a scale word, or a number with thousands separators. Percentages are never checked, nor are small bare numbers.
- **The check compares values, not periods.** A cited fact is looked up by its filing and concept, and every value that filing reports under the concept counts ([`faithfulness.fact_values`](../src/filing_analyst/evals/faithfulness.py)), so a 10-K's prior-year comparative confirms an amount cited as the current year. A cited page confirms any number printed on it, at any of four scales. A figure from the wrong fiscal period, the failure the FinanceBench error analysis found (Ulta), is caught only by the judge, on questions with gold.
- **Nothing is hidden.** The API lists every figure still unconfirmed in `verifier.unconfirmed` (D-039).

**Measured** (`python -m filing_analyst.evals.check_outcomes`, no model call, [`check_outcomes_test.json`](../evals/results/faithfulness/check_outcomes_test.json)). The traces of the two test runs are read, and the calculator calls in them are re-run from their arguments:

| Test run, 196 answers | Final agent | Single agent with verifier |
|---|---|---|
| Flagged by the verifier | 77 | 80 |
| Second reply did not replace the answer | 7 (all peer or screen) | 3 (all screen) |
| Critic revisions; flagged; revised again | 3; 2; 1 | none |
| Flagged critic revision shipped | 1 (`analyst_screen_006`) | none |
| Answers shipped with an unconfirmed amount | 40 | 41 |
| Unconfirmed amounts; equal to a calculator result | 160; 54 | 136; 18 |
| Percentages stated; equal to a calculator result | 718; 501 | 645; 207 |

- **An unconfirmed amount is not necessarily wrong.** The other 106 of the final agent's include arithmetic the answer writes out: `analyst_ratio_020` subtracts capital expenditure from operating cash flow in its text. They are not sorted further, since that would take reading each one.
- **`analyst_screen_006` shows both gaps.** The verifier flagged 33 amounts, and the reply was not a usable answer, so the first answer stood. The critic then added a missing company; the check flagged 28 amounts of that revision, and the second reply did not revise, so the revision shipped. It was judged correct.
  - **Found 2026-12-22:** that shipped revision contains a wrong figure. It gives Starbucks' fiscal 2024 revenue as $35,976.0M; the 10-K says $36,176.2M, and the figure given is fiscal 2023's, rounded. The ratio moves from 7.68 to 7.72 and the list of companies is still right, so the judge passed it. The check had flagged the figure. Peer and screen questions are scored on the companies named, not on every figure beside them.
- **Percentages are most of what ratio and trend answers conclude**, and nothing reads them. 501 of the final agent's 718 equal a calculator result at the precision written, which makes them computed, though not checked against their inputs' sources. Of the single agent's 645, 207 do: it writes more of its percentages without the calculator.

**Decision: the frozen agent is not changed; the docs now say what it does.** The test was run once on this configuration (D-037), and replay reproduces those answers. Changing what ships would change scored answers, and measuring the change on test would reuse the test set. README, PRODUCT, ROADMAP and WALKTHROUGH now say "sent back once; any left unconfirmed are listed", and that percentages are not checked.

**Next, for the next frozen version, kept or dropped by a rule written before it runs on dev and stress:**
- a critic revision the check still flags falls back to the answer before it;
- a cited fact confirms an amount only with a value for the period the answer gives it;
- the verifier checks a stated percentage against the calculator results and cited facts it can be computed from;
- an answer kept with unconfirmed amounts says so in its text, not only in the API field.

## D-049 Exact intervals for accuracy near 100%

**Context.** The review of 2026-12-09 found that the README gave the final agent's 195 of 196 as 0.995 (0.985 to 1.000). Every summary's interval is a percentile bootstrap of the per-question scores ([`stats.bootstrap_ci`](../src/filing_analyst/evals/stats.py)). No resample of 195 right answers out of 196 can score above 1.0, so the upper end sits at 1.0, and the lower end is too high: the method covers less than 95% near the ends of the range.

**Decision.** The analyst test's accuracies, the only ones near 100%, are reported with the Clopper-Pearson interval (`stats.exact_ci`), which inverts the exact binomial test and covers at least 95% for every true rate. `python -m filing_analyst.evals.intervals` computes it from a run's rows, with no model call, and saves it beside the bootstrap interval the summary reports.
- The committed summaries keep their bootstrap intervals: a test recomputes every summary from its rows, and they are the record of each run.
- Paired differences keep the paired bootstrap and the exact McNemar test (D-010).
- The FinanceBench and Finance Agent Benchmark tables, far from 100% or on a 0 to 100 score, keep the bootstrap.

**Result** ([`intervals/analyst_test.json`](../evals/results/intervals/analyst_test.json)):

| Analyst test, 196 questions | Correct | Bootstrap | Exact |
|---|---|---|---|
| v2 pipeline | 183 (0.934) | 0.898 to 0.969 | 0.889 to 0.964 |
| Oracle | 192 (0.980) | 0.959 to 0.995 | 0.949 to 0.994 |
| Single agent with verifier | 193 (0.985) | 0.969 to 1.000 | 0.956 to 0.997 |
| Final agent | 195 (0.995) | 0.985 to 1.000 | 0.972 to 1.000 |

The exact intervals start 0.9 to 1.3 points lower. No comparison changes: those are paired. The README now leads with the paired gain over the pipeline and the outside reference, and gives the overall accuracy after them, with this interval and the D-044 limit beside it.

## D-050 A table look-up for structured comparisons, and what the agent adds to it

**Context.** A review on 2026-12-22 pointed out that `/compare` and `/screen` take tickers, a ratio and fiscal years, turn them into an English sentence, and send agents to answer it. For structured input, a query on the XBRL store is the obvious first thing to try, and it was never measured. All 11 of the final agent's wins over the pipeline are on these two question types (D-037), so the missing baseline matters.

**Known before the run.** The gold for both types is computed from the same facts (D-032), so the look-up should match it almost by construction. A high score is not evidence of a better system. It says that when the input is already structured, the question doesn't need a model.

**The look-up** ([`tools/ratios.py`](../src/filing_analyst/tools/ratios.py)). Each input is the value in the latest-filed 10-K that reports the fiscal year. The gold takes the value from one named 10-K, so the two can differ on restated years. A company without an input gets an empty cell and the reason.

**The measure** (`python -m filing_analyst.evals.table_baseline`, no model call): the test split's peer and screen questions, exact match on company names, beside the saved verdicts of the pipeline, the single agent and the final agent.

**The rule.** If the look-up answers at least as many as the final agent, structured requests get it: a `POST /ratios` endpoint, and the Compare and Screen pages show its table first, with the agent's cited answer as the second step. The agent itself does not change. If it answers fewer, only the measure is recorded.

**Result** ([`table_baseline/analyst_test.json`](../evals/results/table_baseline/analyst_test.json)):

| Test questions | Table look-up | Pipeline | Single agent | Final agent |
|---|---|---|---|---|
| 19 peer comparisons | 19 | 14 | 17 | 19 |
| 7 screens | 7 | 0 | 7 | 7 |

The look-up answers all 26, in about 10 ms at the median and with no model cost. The final agent also answers all 26, at a median of 142 s for a comparison and 150 s for a screen (SCALING.md). The rule is met, so `POST /ratios` and the table on the Compare and Screen pages are added.

**What this changes.** For a ratio of tagged figures, asked with a form, the agent adds citations and an explanation, not accuracy. Its case is a question that arrives as text, needs a figure XBRL doesn't tag, or needs a reason. The table also answers for any covered company and year, so the replay demo is no longer limited to the evaluated questions on those two pages.

**Shown with the table:** each company's year end, and a warning when they are over a quarter apart. The same review found that `analyst_peer_009` ranks NVIDIA's fiscal 2024, which ended in January 2024, against AMD's, which ended eleven months later. The answer is right by the companies' labels and by the gold, and neither says that the periods don't line up.

## D-051 Is the gain the agent, or the context?

**Context.** The same review re-ran the pipeline's retrieval on the multi-company questions. The pipeline shares one 4,000-word context among all the companies a question names: on the stress set, 3 to 10 or more. It names the companies' filings correctly and then has no room for their figures. So the +5.6 points of D-037 compare an agent with per-company workers against a single call that was short of context, and a single call with enough context was never run.

**The arm** ([`analyst_per_company.toml`](../evals/configs/analyst_per_company.toml)): the v2 pipeline, one model call, with 4,000 words for each company named. The output limit is 16,384 tokens instead of 4,096, because 10 of the oracle's 60 stress replies were cut off. Everything else is unchanged.

**Where.** The 60 stress questions, once. Not the test split: its one run is spent. Questions about one company get the same input as before, so analyst dev is not run.

**How it is read, written before the run.** Paired with the final agent's stress run (59 of 60), same judge:
- At most 2 net questions behind: the gain on multi-company questions comes from giving each company its own context, and the agent is not shown to be needed for it. README and PRODUCT say so, and the next version starts from this pipeline.
- 3 or more net behind: the agent does something that context alone doesn't. The gap and its cost are reported.

Either way the frozen agent stays the one served, since it is the one the test run measured.

**Result (2026-12-22,** [`compare/per_company_context.json`](../evals/results/compare/per_company_context.json), [`summary.json`](../evals/results/answers/analyst_per_company/rag_w4000_per_company/summary.json)**).**

| Stress set, 60 questions | Correct | Generation cost, all 60 | Input tokens | Latency p50 / p95 |
|---|---|---|---|---|
| Pipeline, 4,000 words shared (D-036) | 4 | | | |
| **Pipeline, 4,000 words per company** | **57** | $7.29 | 3.8M | 17 / 44 s |
| Final agent | 59 | $51.13 | 26.1M | 181 / 509 s |

- Paired with the final agent: 1 win, 3 losses, −3.3 points (−10.0 to +3.3), p = 0.625. Two net behind, so the first reading applies.
- **The gain on multi-company questions comes from giving each company its own context.** The agent is not shown to be needed for it, and costs about seven times as much and takes about ten times as long.
- **The misses:** `combined_006` is declined, `peer_002` hedges between two companies, and `screen_004` leaves out Pfizer. The agent's one miss, `combined_004`, is answered here.
- **What this doesn't show.** 60 questions cannot separate 57 from 59. The set is also a development set the agent was tuned on, which favours the agent, and the new arm ran on it once. On the analyst test split the arm has not been run, and won't be.
- **What the agent still has:** tool access to filings a router would not pick, recorded arithmetic, the verifier and critic. None of these has been shown to improve accuracy over this arm.

**What changes.** README and PRODUCT say this where they give the agent's gain. The next version starts from one call with a context per company, adds the verifier, and keeps an agent only where a rule shows it earns its cost. The served agent stays as tested.

## D-052 A cited XBRL fact is shown with its stored value, period and filing

**Context.** The page listed a cited fact as the text the agent wrote, such as "Revenues, fiscal year 2025, accession 0000018230-26-000008": no value, no period end and no link, although PRODUCT.md promises them. Some of these citations name no XBRL fact at all.

**Decision.** When the API builds a response, it looks up each cited concept and accession in the facts store ([`tools/cited.py`](../src/filing_analyst/tools/cited.py)) and returns the matching rows as `reported`. The page shows them as a table with links to EDGAR, and lists the citations that match no row as such. The answer, the trace and the verifier's result are unchanged, so nothing that was scored moves.

## D-053 The public demo: one container, replay only

**Context.** Trying the system meant cloning it and downloading 181 MB. A public address removes that step. It must not be able to spend model credits, and it should cost close to nothing when nobody is using it.

**Decision.** One Cloud Run service built from the `demo` target of the [`Dockerfile`](../Dockerfile) and deployed by [`deploy/cloud_run.sh`](../deploy/cloud_run.sh).
- **Replay only.** The replay settings and the bundle (D-042) are in the image. The container has no model credentials, and its service account has no roles, so a changed setting still could not call a model. The ratio tables (D-050) are computed live from the bundled facts and work for any covered company.
- **Two processes in one container.** Streamlit is public; the API listens on localhost only. Two services would be the usual split, but the API would then need its own access control and a second cold start, for a demo with one client.
- **Scales to zero, at most one instance.** Zero idle instances means the first visit after a quiet period waits for a start. One instance is the cost limit: whatever the traffic, no more than one container is ever billed. It also means heavy traffic queues; D-040 measured 14 to 17 requests a second for one process on a laptop.
- **CPU only during requests,** with extra CPU at start-up. An open browser tab holds a websocket, which counts as a request, so a tab left open keeps the container billed.
- **Images:** only the last two are kept.

**Not done:** sign-in, a custom domain, a load balancer or a web firewall. The demo holds public data and has nothing to protect beyond its own uptime.
