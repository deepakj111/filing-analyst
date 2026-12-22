# Product: a research assistant for SEC filings

This document says who the system is for, what it has to do, and why each component exists. The build order is in [`ROADMAP.md`](ROADMAP.md); the decision behind this direction is D-031 in [`DECISIONS.md`](DECISIONS.md).

v2 built and measured one capability: answering a question about one filing, with page citations. On FinanceBench that is close to its ceiling (0.94 on dev against an oracle of 0.94). Analysts ask harder things: several companies, several years, figures that need arithmetic, what changed between two filings. This document extends the system to those questions. Each new component is tied to a question it is needed for, and is kept only if an ablation shows it helps.

There are no users. Everything here is designed from published evidence on the work analysts do with filings, not from user research, and it is described that way.

## Is the problem real?

| Claim | Evidence |
|---|---|
| Questions over filings take experts real time | On the [Finance Agent Benchmark](https://arxiv.org/abs/2508.00828), experts averaged 16.8 minutes and $25.66 a question. |
| Models alone don't solve them | The best model in that paper answered 46.8%. On [FinanceBench](https://arxiv.org/abs/2311.11944), GPT-4-Turbo with retrieval got 81% wrong or refused. The [leaderboard's](https://www.vals.ai/benchmarks/fabv2-1) best was about 69.5% in November 2026. |
| Analysts rely on filings | In a [survey of 344 sell-side analysts](https://ideas.repec.org/a/eee/jaecon/v62y2016i1p139-156.html) (Brown et al., 2016), 10-Ks and 10-Qs were among their more useful inputs. |

**What was not found:** a study of how many hours equity analysts spend on filings, the cost of a wrong figure in an analyst's work, or evidence that anyone would pay for this. No claim is made about any of them.

**Time, not model cost, is what a user would weigh.** At the benchmark's $25.66 for 16.8 minutes, expert time is about $1.53 a minute. The served agent's average answer costs about $0.16, or six seconds of that time. Checking an answer costs far more than producing it, so the work went into sources, arithmetic and the list of unconfirmed amounts.

## Who it is for

| Role | What they do with filings |
|---|---|
| Equity research analyst | Builds and updates models from 10-K/10-Q figures, compares a company with its peers, reads MD&A and risk factors for what changed |
| Credit analyst | Tracks leverage, debt maturities, covenants and cash flow over several years. Only cash flow is evaluated here |
| Corporate development / FP&A | Benchmarks against competitors: margins, capex, segment growth |
| Investor relations, strategy | Watches competitors' earnings releases and new filings |

What they do today: find the filing on EDGAR, search it with Ctrl-F, copy figures into a spreadsheet, check the footnotes, and repeat for every company and year. The slow and error-prone parts are finding the right filing and period, fiscal years that don't match calendar years, figures reported under different names, and arithmetic done by hand.

## What it has to get right


1. **Every figure is traceable.** A number in an answer points to a filing page or an XBRL fact (concept, period, accession number). The verifier checks that what is cited holds each amount. It does not compare the period, and percentages are not checked yet (D-048).
2. **It declines rather than guesses.** When the filings don't support an answer, it says so and says what is missing.
3. **Arithmetic is shown.** Ratios and growth rates are computed by a tool, and the inputs and steps are part of the answer.
4. **Periods are explicit.** Every figure carries its fiscal period and period end date, so "FY2024" is never ambiguous (the Ulta case in ERROR_ANALYSIS). The judge counts a figure from the wrong period as incorrect; no program checks the period yet (D-048).
5. **Cost and time per question are bounded.** Each question runs under a step limit and a token budget, and the cost of every answer is recorded.
6. **Answers are reproducible.** The same question against the same filings gives the same answer, from the response cache.
7. **New filings are available soon after they are filed.** Not built: the corpus is fixed for the evaluation. [`SCALING.md`](SCALING.md) says what incremental ingestion would take.

It does not give investment advice, price targets or forecasts. It reports what the filings say.

## Scope

- **Companies:** US SEC filers.
- **Documents:** 10-K, 10-Q, and the earnings releases filed as 8-K Exhibit 99.1.
- **Years:** text for every filing EDGAR has in HTML; XBRL figures from about 2009–2011, when tagging was phased in.
- **Out of scope:**
  - earnings call transcripts (licensed, not public);
  - market prices and market data;
  - non-US filings (20-F, 40-F);
  - normalised or adjusted fundamentals of the kind data vendors sell.

## Jobs, features, and what each one needs

| Analyst job | Feature | Problem it creates | Component it needs |
|---|---|---|---|
| "What was X's segment margin in FY2024?" | Cited Q&A over one filing | Finding the right page in a 100-page filing | `search_filing`: the v2 retrieval core |
| "Compare A, B and C on capex intensity over 3 years" | Peer comparison | One search can't cover 9 company-years | A plan that splits the question; one worker per company, run in parallel |
| "Which of these 12 companies had falling gross margin?" | Screening | Text search can't scan 24 filings | `xbrl_facts`: SQL over XBRL facts |
| "What's the free cash flow trend?" | Calculations | Model arithmetic is unreliable, and analysts need to check it | `calculator`, with every step logged |
| "What changed in risk factors since last year?" | Change detection (**not built**, D-032) | The answer is a difference between two long sections | `read_section` plus a section diff |
| "Give me a one-page brief on X" | Research brief (**not built**, D-039) | Long output means more chances of an unsupported claim | A verifier that checks every figure against its source |
| "Show me Q3 as soon as it lands" | New filings (**not built**, see SCALING.md) | Freshness | Incremental ingestion from EDGAR's filing feed |
| Earnings season | Earnings releases | The release comes weeks before the 10-Q, and has no XBRL statements | `search_filing` over 8-K Exhibit 99.1 |

## Architecture

```mermaid
flowchart LR
    Q[Question] --> A[Agent: plans, calls tools, writes the answer]
    A --> T1[xbrl_facts: SQL over XBRL facts]
    A --> T2[search_filing: retrieval in one filing]
    A --> T5[calculator]
    A -->|peer comparison| W[Workers, one per company, in parallel]
    W --> T1 & T2 & T5
    A --> V[Verifier: every figure against its page or fact]
    V --> R[Answer with citations, steps, cost]
    T2 --> I[(On-demand filing index cache)]
    T1 --> D[(DuckDB of XBRL company facts)]
    I & D --> E[EDGAR: filings, companyfacts]
```

### Tools
1. **`xbrl_facts`**: SQL over SEC `companyfacts` loaded into DuckDB. Gives tagged figures exactly and cheaply, with concept, period and accession number. It is tried first for figures. Builds on `facts/companyfacts.py`, which already handles the fiscal-year and restatement traps (D-020).
2. **`search_filing(company, form, period, query)`**: the v2 retrieval pipeline (256-word chunks, dense search, a word budget), inside one filing. The filing is fetched, parsed and indexed the first time it is asked about, and the index is cached. The agent picks the company and period as tool arguments. That replaces the regex router and its known year-parsing limits (D-030).
3. **`read_section(filing, section)`**: one whole section (Item 1A, Item 7, a note), for diffs and for reasoning that needs all of a section. **Built, then dropped** by its keep rule: dropping it changed no question net (D-035).
4. **`calculator`**: arithmetic on named inputs, each step recorded.

### Agent
- **One agent with tools is the default.** Workers run in parallel only for peer comparisons, where the per-company work is independent. That split beat the single agent on the stress set (55 of 60 against 46, or 51 with twice the steps, D-036). A later test found that one call with a separate context per company does about as well (57 against the finished agent's 59) at a seventh of the cost, so the next version starts from that (D-051).
- **Every run has a step limit, a token budget and a time limit.** Every tool call is traced: arguments, result size, latency and cost.
- **A form needs no agent.** Compare and Screen take tickers, a ratio and years, and a query answers those exactly (D-050). The pages show that table first. The agent is for questions that arrive as text, need a figure XBRL doesn't tag, or need a reason.
- **The verifier runs before an answer is returned.** It checks every amount against the fact or page it cites: the value, not its period. Amounts that fail go back to the model once, to correct, cite or drop. Whatever comes back is returned, and the response lists the figures still unconfirmed. A critic's revision is checked the same way, also once (D-036, D-048).

## Why retrieval stays

Agents don't replace retrieval. Retrieval becomes one of the agent's tools, and the question becomes which tool to use and at what cost.

- **XBRL doesn't cover most of what analysts ask.** It has no MD&A explanations, guidance, risk factors, litigation or accounting-policy changes. Operating KPIs and non-GAAP figures are untagged, or tagged with company-specific concepts.
- **Earnings releases have no XBRL statements.** During earnings season, text is the only source of the new figures.
- **XBRL is inconsistent across companies.** Revenue alone has several concepts in use; there are sign conventions, restatements and dimensional segment facts. The verifier needs the filing page to confirm a figure, and so does an analyst who wants to click through to it.
- **Reading whole filings costs too much.** On FinanceBench dev, the whole filing as context scored 0.96 against 0.94 for retrieval: the same answers except one noisy question, at about 10x the generation cost ($10.67 vs $1.10 for 51 questions) and about twice the median latency (10.5 s vs 5.8 s). In an agent, a 3-company, 3-year comparison would read about nine filings, close to a million tokens per question.

On the analyst set, the agent ran with XBRL only, text search only, both, and whole-section reading in place of search (ROADMAP step 4). Both `xbrl_facts` and `search_filing` were kept; whole sections were not (D-035, D-036).

## What the service exposes

The API runs the final agent of D-037, built by the same function as the eval runs (D-039). `POST /ask` takes any question. `POST /ratios` returns the table for a comparison or a screen with no model call (D-050). `POST /compare` (peer comparison) and `POST /screen` (screening) take tickers, a ratio and fiscal years, and write the question in the analyst set's wording. Each answer carries its status (answered, declined, or no answer), page and XBRL citations, calculations, the verifier's and the critic's results, cost and the trace. Change detection and research briefs have no endpoint: neither has an evaluated version.

## What it won't build, and why

| Not built | Why |
|---|---|
| A vector database service | A filing is a few hundred chunks. An in-memory search over a cached per-filing index is enough, and indexes are built on demand rather than for all of EDGAR in advance. |
| BM25/hybrid search, cross-encoder reranking | Tested on FinanceBench and rejected: BM25, hybrid and two small MS MARCO rerankers lowered ranking quality on financial tables (D-012, D-015). Larger rerankers were not tried. |
| A graph of entities (GraphRAG) | Analyst questions here are about companies, periods and figures, which XBRL already structures. No question type needs relations between entities. |
| Fine-tuned embeddings or models | One retrieval miss on 51 dev questions; there isn't enough labelled data to fine-tune without overfitting. |
| More agent roles | Each role is another prompt to maintain and another source of coordination errors. Parallel workers are used only where the work is independent. |
| Trading, recommendations, forecasts | Out of scope: the system reports what filings say. |

## Related work, and what is different

Commercial tools already do this, with licensed data this project lacks: AlphaSense, Hebbia, Daloopa, Rogo and Bloomberg's and FactSet's assistants among them. In the open, [EdgarTools](https://github.com/dgunning/edgartools) reads filings and XBRL in Python, [Dexter](https://github.com/virattt/dexter) is a financial research agent, and [FinVeriQA](https://arxiv.org/abs/2611.25071) describes routing, tool use and evidence checking close to this design. None was run on these test sets, so no comparison is claimed.

The parts here are not new. What this adds is a measurement of which of them help, with the rule for each written before its run and the failures kept:
- **Workers per company** helped, and a separate context per company explains most of it (D-051). A [study of agent systems](https://arxiv.org/abs/2512.08296) also finds that the value of several agents depends on whether the task splits.
- **BM25** did worse here, as on the [same questions elsewhere](https://arxiv.org/abs/2602.17981), and better on a [larger set](https://arxiv.org/abs/2604.01733) with the company and year in each query (D-012).
- **Long context** scored about the same as retrieval at 8 to 10 times the cost (D-030), in line with [earlier work](https://arxiv.org/abs/2407.16833).

## Using it in a regulated firm

This is a demo over public data. It has not been validated for use in a bank, broker or adviser, and claims no compliance with any rule. These are the ones an adopter would meet first; it is a reading of public texts, not legal advice.

- **Model risk.** US bank supervisors' guidance is [SR 26-2](https://www.federalreserve.gov/supervisionreg/srletters/SR2602.htm) (April 2026), which replaced SR 11-7 and leaves generative AI out of its scope. A bank would still need its own validation. The frozen setup, held-out test and recorded limits here are inputs to one, not a substitute.
- **Research and communications.** At a FINRA member, text from this tool in a research report or client message falls under rules [2241](https://www.finra.org/rules-guidance/rulebooks/finra-rules/2241) and [2210](https://www.finra.org/rules-guidance/rulebooks/finra-rules/2210) like any other text. The firm is responsible for it, so a person has to check and approve it.
- **EU AI Act.** Answering questions about companies' filings is not one of the high-risk uses in Annex III of the [regulation](https://eur-lex.europa.eu/eli/reg/2024/1689/oj). Transparency duties can still apply; the page says that answers are written by an AI model.
- **Missing for such use:** sign-in and roles, a retained and tamper-proof log of questions and answers, a sign-off step, validation by someone independent, monitoring after a model change, and terms with the model provider.

What is in place: each answer carries its sources, calculations, unconfirmed amounts, model name and full trace; the tested setup is fixed; and the service's logs hold counts and tool names, never question text.

## Build or buy

- **Managed retrieval services** (for example Vertex AI RAG Engine or Vertex AI Search) would index documents faster than building it ourselves.
  - They don't give control over the things the evaluation depends on: page-level citations, the chunking of financial tables, fiscal-year logic, and an exact response cache for reproducible runs.
  - Their cost per query is harder to attribute.
  - For plain document Q&A they would be the right choice. Here, the filing-specific parsing and the evaluation are the product.
- **Financial data vendors** sell normalised fundamentals, transcripts and estimates. This system uses only free SEC data. The trade-off is normalisation: it has to deal with XBRL's inconsistencies itself, which is why the verifier and the analyst set test them.

## How it is evaluated

| Level | Set | What it measures |
|---|---|---|
| Tool | FinanceBench (51 dev, 99 test) | `search_filing`: retrieval hit@k, answer accuracy at a word budget, against closed-book, oracle and whole-filing baselines. Done in v2. |
| System | Analyst set (built for this, ROADMAP step 2) | The agent on multi-company, multi-year, ratio, screening, narrative, earnings-release, unanswerable and false-premise questions. Change detection was cut (D-032). Every ablation runs here. |
| External | Finance Agent Benchmark (Vals AI) | Analyst research tasks over SEC filings, graded by a rubric. Only 27 questions are public; the leaderboard is scored on a private test set (top about 69.5%, Gemini 3.8 Flash 65.8% as of 2026-11-19). Used as a reference, not for tuning. |

**Reported for every run:**
- accuracy with 95% intervals, by question type;
- cost per question;
- latency p50/p95;
- steps and tool calls per question;
- the share of figures the verifier confirms, over figures precise enough to check (D-046: a round figure like "$5 billion" matches a page by chance about a third of the time);
- decline precision (declines on unanswerable questions vs declines on answerable ones), by the judge and by the status the API shows (D-043, `python -m filing_analyst.evals.declines`). On the analyst test split, the final agent declines the 9 unanswerable questions and no answerable one, but its own flag, which sets the API's status, marks only 1 of the 9. Reading the status from the answer's first sentence was tried and failed its rule: 7 of the 9, and one correct answer marked declined (D-045).

The rules from v2 carry over:
- Keep rules are written before a run.
- Comparisons are paired.
- The analyst set's test split is run once, after every dev decision.
- Gold is checked by machine, never hand-labelled (D-024).

## Risks

- **A ratio is only as good as its definition.** Figures are taken as each company tags them. Net margin includes discontinued operations, so Johnson & Johnson's fiscal 2023 margin is lifted by a one-off gain. Free cash flow is operating cash flow less capital expenditure, and a company with two capital expenditure lines can lose one (D-037). Per-share figures are not adjusted for later splits.
- **Fiscal years with the same label can end eleven months apart.** The pages warn about it; the agent's answers give each year end but rank by label (D-050).
- **XBRL concepts differ across companies.** A screening question can silently compare different things. The analyst set includes companies that use different revenue concepts, on purpose.
- **Agent cost grows with the number of steps.** Budgets are enforced, and cost per question is reported next to accuracy.
- **EDGAR limits automated access** to 10 requests per second with a declared user agent. Fetches are throttled and cached.
- **The analyst set grades the agent against its own data source.** Numeric gold comes from the XBRL facts `xbrl_facts` serves, and release gold from a 10-Q the store also holds. On 145 of 156 such test questions the agent's queries returned every gold value, so the set can't show an error the gold and the store share (D-044). The Finance Agent Benchmark is the check that has no such link; a release set graded against a store as of each release date would close the release gap.
- **Contamination.** FinanceBench has been public since 2023. The analyst set uses filings from 2025–26, which makes it less likely that its questions or answers were in a model's training data.
- **Model cost of evaluation.** The eval runs' response cache replays 188 of the 196 analyst test answers with no model calls, so the demo runs without cloud credentials; the other 8 return 503 (D-039).
