# filing-analyst

- **Built:** a research agent for the SEC filings of 33 companies. It queries XBRL facts, searches the filings and computes with a calculator, gives a question about several companies one worker per company, and cites every figure to a filing page or an XBRL fact. Before the answer is returned, a program checks each amount against what it cites, sends the ones it can't confirm back to the model once, and lists any still unconfirmed with the answer.
- **Found:** its gain over a retrieval pipeline comes entirely from questions spanning several companies (D-037). On a public benchmark graded by human-written rubrics, the harder test, 20 of 27 answers stop at its 6-step limit (D-038).
- **Next:** a test set whose gold the tools can't read, such as figures in the filing text that XBRL doesn't tag (D-044), and a "declined" status set by the model instead of read from its answer (D-045).

![The Compare page: Microsoft, Oracle and Salesforce's fiscal 2025 operating margins, answered with cited pages, XBRL facts, calculations and the verifier's check](docs/img/demo.gif)

*A replayed test question on the Compare page: one worker per company, each figure checked against the cited pages and facts, and the calculations behind each margin ([`docs/WALKTHROUGH.md`](docs/WALKTHROUGH.md)).*

- **Against a retrieval pipeline, on 196 held-out analyst questions run once:** +5.6 points (paired 95% interval +2.6 to +8.7), 11 questions won and none lost, all of them peer comparisons and screens (D-037).
- **Outside reference:** 47.2 of 100 on the 27 public questions of the Finance Agent Benchmark, graded by rubrics people wrote, with no stock-price tool (D-038).
- **Accuracy on the analyst set is near its ceiling:** 0.995 correct (exact 95% interval 0.972 to 1.000), against 0.934 for the pipeline and 0.980 for an oracle given the gold pages (D-049). The numeric gold is built from the same XBRL facts the agent queries, so this shows it finds and combines the right rows, not that it reads them from the text (D-044).
- **Retrieval core:** on FinanceBench's test split, retrieval matches the oracle at 0.91 (D-030).

188 of the 196 analyst test answers replay from the eval runs' response cache, so the whole stack can serve them with no cloud credentials. The other 8 return 503. What replay needs is a 181 MB download ([Run it](#run-it)).

Every component was kept only by a rule written before its run, and every result links to a committed run file. Why the system exists and what each part is for: [`docs/PRODUCT.md`](docs/PRODUCT.md). What it took to get here: [`docs/ROADMAP.md`](docs/ROADMAP.md) and the 49 decisions in [`docs/DECISIONS.md`](docs/DECISIONS.md).

## What it does

| Page and endpoint | What it answers |
|---|---|
| **Ask** (`POST /ask`) | Any question about the 33 covered companies: a figure, a trend, a ratio, an explanation from MD&A, an earnings release |
| **Compare** (`POST /compare`) | Which of a few companies had the highest or lowest value of a ratio in a fiscal year |
| **Screen** (`POST /screen`) | Which of a list of companies saw a ratio fall from one fiscal year to the next |

Every answer comes with:
- its status: answered, declined (the filings don't support it), or no answer, never an empty one. The status "declined" comes from the agent's own flag, which it sets on only 1 of the 9 unanswerable test questions, though all 9 answers say the figure is not reported (D-043; a fix from the answer text failed its test, D-045);
- the cited pages, each linked to the filing on EDGAR, and the cited XBRL facts with their accession numbers;
- the calculations, with their inputs;
- the figures the verifier could not confirm, and the critic's verdict;
- steps, tokens, an estimated cost, and the trace of every tool call.

It does not give investment advice or forecasts. It reports what the filings say, and declines when they don't say it.

## How it works

```mermaid
flowchart LR
    Q[Question] --> N{Names two or<br/>more companies?}
    N -->|no| A[Agent, 6 steps]
    N -->|yes| W[One worker per company,<br/>in parallel, 6 steps each]
    W --> C[Combining agent<br/>with the calculator]
    A & W --> T[xbrl_facts: SQL over XBRL facts<br/>search_filing: retrieval in one filing<br/>calculator]
    A & C --> V[Verifier: every amount<br/>against what it cites]
    V -->|unconfirmed figures,<br/>sent back once| A & C
    V --> K[Critic: accepts or revises;<br/>a revision is checked once too]
    K --> R[Answer with citations,<br/>calculations, checks, cost]
```

- **Tools.** `xbrl_facts` gives tagged figures exactly, from SEC's company facts in DuckDB, and handles fiscal years that aren't calendar years. `search_filing` is the v2 retrieval core: dense search over 256-word chunks of one named filing, indexed on first use. The `calculator` records every step. Whole-section reading was built and dropped by its ablation; EDGAR full-text search was built and left out, since every call needs the live network and breaks exact replay (D-035).
- **Verifier.** Each amount in an answer must appear on a cited page or match a cited fact. Amounts that don't are sent back to the model once, to correct, cite or drop (D-036). Whatever comes back is returned, with the figures still unconfirmed listed: on test, 40 of the final agent's 196 answers keep at least one (160 figures, 54 of them calculator results). The check compares values, not periods: a cited fact confirms an amount that any year of its filing reports under that concept, and a cited page any number printed on it. Percentages are not checked (D-048). A match is chance for under 1% of precise figures, but for about a third of round ones ("$5 billion"; 32% on test, 40% on dev), which the response lists as too round to check (D-046).
- **Workers.** A question about several companies gets one worker per company; a combining agent compares their reports. On the stress set this took the agent from 46 to 55 of 60 (D-036).
- **Critic.** One call reads the question, the tool results and the answer, and accepts it or revises it (stress 56 to 59 of 60).
- **Limits.** A step limit, a token budget and a time limit per question. The model is `gemini-3.8-flash` on Vertex AI, and every call is cached by its full request.

## How it is evaluated

| Level | Set | What it measures |
|---|---|---|
| Tool | FinanceBench open sample (51 dev, 99 test) | Retrieval and cited answers about one filing, against closed-book, oracle and whole-filing baselines |
| System | Analyst set (100 dev, 196 test), built for this | The agent on single figures, trends, ratios, peer comparisons, screens, narrative, earnings releases, unanswerable and false-premise questions over 33 companies |
| External | Finance Agent Benchmark, 27 public questions | Analyst tasks over 41 companies, graded by a rubric; a reference, not a leaderboard score |

The rules, carried through every step:
- a keep rule is written in DECISIONS before each ablation runs;
- comparisons are paired, with 95% intervals;
- a test split runs once, after every dev decision, with the setup frozen and committed first;
- gold answers come from XBRL or the filing text by program, never by hand (D-024, D-032).

## Agent results: analyst test split (run once)

196 held-out questions over 10-Ks and earnings releases of 33 companies: single figures, trends, ratios, peer comparisons, screens, earnings releases, narrative, unanswerable and false-premise questions. No question or gold answer is written by a model or by hand: gold comes from XBRL or the filing text by program, and narrative candidates must also pass a model review (D-032). The setup was frozen and committed before the run (D-037). Judged by `gemini-3.1-pro-preview`, with exact 95% intervals ([`intervals/analyst_test.json`](evals/results/intervals/analyst_test.json), D-049); cost is a high estimate from list prices.

| Setting | Correct | Cost per 100 questions | Median latency |
|---|---|---|---|
| v2 pipeline (retrieval, one call) | 0.934 (0.889–0.964) | $2 | 6 s |
| Oracle (gold evidence pages given) | 0.980 (0.949–0.994) | $2 | 6 s |
| Single agent with verifier | 0.985 (0.956–0.997) | $8 | 35 s |
| **Final agent:** per-company workers, verifier, critic | **0.995 (0.972–1.000)** | $16 | 46 s |

- Against the pipeline: +5.6 points (paired 95% interval +2.6 to +8.7), 11 wins and no losses, p = 0.001. All the wins are questions spanning several companies, where the pipeline declines.
- Against the single agent: 2 wins, no losses, not significant. The gain is confined to the 26 questions the orchestrator split by company.
- **Declines** (D-043): the final agent declines all 9 unanswerable questions and none of the 187 answerable ones, as judged. The pipeline declines the 9 and 11 answerable ones, the screens and peer comparisons. But the agent's own flag, which sets the status the API shows, marks only 1 of the 9 as declined ([`declines/analyst.json`](evals/results/declines/analyst.json)). A status read from the answer's first sentence caught 7 of the 9 and marked one correct answer declined, so it failed its rule and is not used (D-045).
- The one miss is a gold error found in review (EOG's capital expenditures take only one of two lines). It is listed, not edited, and raw accuracy is the headline.
- The set is built by the same code as the development sets, so this is a held-out split, not an outside benchmark.
- **The tool serves the gold's source** (D-044). Numeric gold is a row of SEC's XBRL company facts, and `xbrl_facts` serves the same snapshot. On 145 of the 156 questions whose gold is an XBRL row, the agent's own queries returned every value the gold was built from. That includes 12 of the 21 earnings-release questions, where the later 10-Q, the gold's source, is in the store. The gain over the pipeline is all on these questions; on the 40 with text or absence gold, both score 40 of 40 ([`gold_exposure/analyst_test.json`](evals/results/gold_exposure/analyst_test.json)). The score shows the agent finds, combines and cites the right figures, but an error the gold and the store share can't show as a miss. The Finance Agent Benchmark below, with rubrics written by people, is the harder measure.

## Outside reference: Finance Agent Benchmark public questions (run once)

The 27 public questions of the [Finance Agent Benchmark](https://huggingface.co/datasets/vals-ai/finance_agent) (Vals AI, v2.1): analyst tasks over 41 companies, most outside the corpus above, each graded by a rubric of weighted criteria. The frozen final agent's orchestrator, verifier, critic, model and 6-step limit ran unchanged. Its tools reach any company on EDGAR as it stood on 2026-03-31, and its system prompt was adapted to them: a fixed date, where filings hold earnings releases and deal news, and a rule to decline the price parts of a question (D-038). It has no stock-price or web-search tool. Each answer is graded against its rubric by `gemini-3.1-pro-preview`.

| Questions | Score (0–100) | All must-pass criteria met |
|---|---|---|
| All 27 | 47.2 (33.5–60.9) | 9 of 27 |
| 20 that need no stock price | 52.3 (34.9–68.9) | 9 of 20 |
| 7 that need a stock price | 32.8 (20.2–42.9) | 0 of 7 |

- **This is a reference, not a benchmark score.** The benchmark's grader is not public, the leaderboard uses a private test set, and 27 questions give wide intervals.
- **The 6-step limit, chosen on the analyst set, decides most of it.** 20 answers stopped there. Questions split by company (6 steps per worker) average 63; those one agent answers average 34.
- **Two answers came back empty** at the step limit. The API returns such an answer with the status "no answer" (D-039).
- About $29 per 100 questions to generate; median 2 minutes per question.
- The dataset has no license, so the repo holds the answers and verdicts but not the questions or rubrics.

## Run it

```bash
uv run python -m filing_analyst.evals.replay_bundle fetch   # 181 MB, into data/
docker compose up --build                                   # then open http://localhost:8501
```

`fetch` downloads the replay bundle from the GitHub release `replay-bundle-1` (D-042). It holds what a replay of the analyst test answers reads: the 33 companies' filings and their search indexes, the XBRL facts store, and the 2,662 response-cache entries those answers hit, 956 MB unpacked. It checks the archive's SHA-256 against [`evals/replay_bundle.json`](evals/replay_bundle.json) before extracting, and never overwrites a file already in `data/`. Without uv: download the archive named there, check its SHA-256, and extract it into `data/`.

A scripted tour of the pages and the API, for a recording, is in [`docs/WALKTHROUGH.md`](docs/WALKTHROUGH.md).

The pages ask the API, which runs the final agent exactly as it was tested (D-037, D-039). Compare and Screen write their question in the analyst set's own wording.

By default the stack runs in **replay mode**: answers come from the response cache, with no cloud credentials. Only the evaluated questions are served, which the pages list: 188 of the 196 analyst test questions. The other 8 had a model turn the cache did not store at the time (D-039). Live answers from Vertex AI use `compose.live.yaml`, which mounts gcloud application-default credentials.

To check that the API answers exactly as the evaluation did, run this against the running stack. It checks every analyst test question: the 188 must be identical in answer, cited pages and cited facts, and the 8 must return 503. It passes against the compose stack on a fresh clone with only the fetched bundle ([`replay_analyst_test_final_http_compose_bundle.json`](evals/results/api/replay_analyst_test_final_http_compose_bundle.json), D-042). Without `--url`, it starts the API in-process.

```bash
uv run python -m filing_analyst.evals.api_replay analyst_test final --url http://localhost:8000
```

Replay needs only the bundle. Live mode needs the full analyst corpus under `data/`, built from EDGAR (set `SEC_USER_AGENT`):
- `python -m filing_analyst.datasets.analyst_filings fetch`, then `... analyst_filings exhibits` and `... analyst_releases fetch`, download the 10-Ks and earnings releases.
- `python -m filing_analyst.tools.facts load --analyst-set` loads the XBRL facts store.

```bash
curl -s localhost:8000/compare -H 'content-type: application/json' \
  -d '{"tickers": ["MSFT", "ORCL", "CRM"], "ratio": "operating_margin", "fiscal_year": 2025}'
```

`GET /examples` lists every evaluated question with the request body that asks it. `GET /companies` and `GET /metrics` list what `/compare` and `/screen` accept.

**Load.** In replay mode, one API process answers a single client in 49 ms at the median and levels off at 14 to 17 requests a second. Every response stayed identical to the evaluation at up to 32 clients at once ([`load_one_process_after.json`](evals/results/api/load_one_process_after.json), D-040). The load test also found that every XBRL query reopened the facts database; opening it once per process cut the median from 174 ms. Live, the model sets the pace: 45 s of model time and about $0.16 per question on the final run. [`docs/SCALING.md`](docs/SCALING.md) covers what changes for many users and for all of EDGAR.

```bash
uv run python -m filing_analyst.evals.load_test --url http://localhost:8000 --label mine
```

## The retrieval core (v2, tag `v2.0`)

Before the agent, v2 built and measured one capability: cited answers about one filing. It is now the `search_filing` tool, and the agent's FinanceBench check had to match it (47 of 51 dev questions against its 48, D-035). The first version, and why it was rebuilt, is under the [`v1-prototype`](https://github.com/deepakj111/filing-analyst/tree/v1-prototype) tag, with a postmortem in [`docs/V1_POSTMORTEM.md`](docs/V1_POSTMORTEM.md): its benchmark turned out to be invalid.

### Retrieval

FinanceBench open sample: 150 expert-written questions about 32 companies, searched over all 358 parseable filings from 40 companies, split into 51 dev and 99 test questions. Every choice was made on dev. The **test split was evaluated once for retrieval** (D-016), and once for answers, with the setup frozen and committed before the run (D-030).

The final setup is dense retrieval with `gemini-embedding-001` over 256-word page-bounded chunks, with questions routed to the filings of the company and fiscal year they name.

| Test split (n=99) | Evidence hit@5 | Evidence MRR@20 | Strict hit@5 |
|---|---|---|---|
| Filing known (the analyst picked it) | 0.97 | 0.69 | 0.96 |
| **All 358 filings, routed by company + year** | **0.92** [0.86, 0.97] | **0.63** [0.56, 0.70] | **0.88** |
| All 358 filings, no routing | 0.90 | 0.61 | 0.84 |

*Strict* counts only FinanceBench's gold page. *Evidence* also counts a page in another filing that contains the same evidence: annual reports wrap 10-Ks, and earnings releases repeat financial statements (D-014).

What was tried and why each choice was made, with paired confidence intervals, is in [`docs/DECISIONS.md`](docs/DECISIONS.md):
- 256-word chunks beat whole pages and 512-word chunks at a fixed context budget (D-011).
- BM25 and hybrid search lowered ranking quality even with a finance-aware analyzer, so they were rejected (D-012).
- Routing by company and year gives a small ranking gain that replicated on test (evidence MRR +0.023 [+0.005, +0.050] on dev, +0.025 [+0.007, +0.049] on test; D-013, D-016). A gap to the known-filing ceiling remains.
- Open cross-encoder rerankers (MS MARCO MiniLM and TinyBERT) lowered evidence MRR from 0.70 to 0.33–0.42 by demoting financial-statement tables, so they were rejected (D-015).

Every wrong or declined answer in the settings with documents, on dev and on test, is tagged with a cause in [`docs/ERROR_ANALYSIS.md`](docs/ERROR_ANALYSIS.md). In the main setting, the misses are disputed gold answers, one abbreviation retrieval miss and one fiscal-year naming mismatch, with no arithmetic or reasoning errors. Closed-book is wrong on 11 of the 41 questions it answers (27%), retrieval on 2 of 49 (4%), both of them disputed gold. The two causes it found became candidate arms, each with a keep rule written down before it ran. Abbreviation expansion fixed the PPNE miss and lost nothing, so it was kept. The fiscal-year note passed the rule on a single noise flip, didn't fix its Ulta target, and was rejected (D-026).

### Answers

**Test split (99 questions), run once** with the setup frozen and committed beforehand: retrieval at 4,000 words with abbreviation expansion and the default thinking budget (D-030). Judged correct / incorrect / declined, with 95% bootstrap intervals.

| Test split (n=99) | Correct | Declined | Generation cost | Latency p50 / p95 |
|---|---|---|---|---|
| Closed-book (no documents) | 0.53 [0.42, 0.63] | 0.23 | $0.73 | 9.7 s / 44.4 s |
| Oracle (the gold evidence pages) | 0.91 [0.85, 0.96] | 0.05 | $0.82 | 6.2 s / 18.3 s |
| Retrieval, 2,000 words | 0.84 [0.76, 0.91] | 0.10 | $1.59 | 7.6 s / 16.0 s |
| **Retrieval, 4,000 words** (final) | **0.91** [0.85, 0.96] | 0.04 | $2.33 | 7.9 s / 26.6 s |
| Long context (the whole filing, about 72k words) | 0.94 [0.89, 0.98] | 0.02 | $19.69 | 12.3 s / 40.2 s |

Paired against the final setup on the same questions ([`test_settings.json`](evals/results/compare/test_settings.json)):
- **Retrieval vs closed-book:** +0.38 [+0.28, +0.48]. Closed-book is wrong on 32% of the questions it answers, retrieval on 5%.
- **Retrieval vs the oracle:** the same score, with 3 questions each way.
- **4,000 vs 2,000 words:** +0.07 [+0.02, +0.12], 7 questions to none. The dev choice (D-018) holds on test.
- **Long context:** +0.03 [−0.02, +0.08], McNemar p = 0.45, at about 8x the generation cost and 1.6x the median latency. It wins 5 questions and loses 2. Two of the wins are questions that don't name the company or year, where it is handed the right filing.

Of the 9 misses:
- 3 are questions where every setting gives the same answer and the gold check flags the gold (D-029).
- 1 (02119, a JPMorgan "liquidation" question the gold check also flags) is answered only closed-book and with long context.
- 2 name no company or no year.
- 1 is a retrieval miss.
- 2 are Ulta's fiscal-year naming, the one system failure seen on both splits.

There are no arithmetic errors. 3 replies stopped at the output-token limit; counting all 3 as wrong gives 0.89 ([`ERROR_ANALYSIS.md`](docs/ERROR_ANALYSIS.md)).

The dev split, the EDGAR set (retrieval 32 of 32 on fiscal 2023–26 numeric questions, closed-book 5), the judge's validation (κ 0.94 against a second model) and the gold check of all 150 FinanceBench answers are in [`docs/DATA_AND_EVAL.md`](docs/DATA_AND_EVAL.md). Raw per-question results are under [`evals/results/`](evals/results/).

## Documents

- [`docs/PRODUCT.md`](docs/PRODUCT.md): who it is for, what it must get right, and why each component exists.
- [`docs/ROADMAP.md`](docs/ROADMAP.md): the seven steps from v2 to this, with what each one found.
- [`docs/DECISIONS.md`](docs/DECISIONS.md): every choice, with the rule written before its run and the result.
- [`docs/DATA_AND_EVAL.md`](docs/DATA_AND_EVAL.md): the sets, how answers are scored, and every result linked to its run.
- [`docs/ERROR_ANALYSIS.md`](docs/ERROR_ANALYSIS.md): every miss of every test run, read and tagged with a cause.
- [`docs/SCALING.md`](docs/SCALING.md): the load test, and what changes for many users and for all of EDGAR.
- [`docs/WALKTHROUGH.md`](docs/WALKTHROUGH.md): the demo, step by step, in replay mode.
- [`experiments/`](experiments/README.md): techniques that failed their keep rule, with their code.

## Development

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync                      # create .venv from uv.lock
uv run pre-commit install    # fast checks on each commit
uv run pytest                # unit tests (no API calls)
uv run pytest -m live        # one real Vertex AI call per model; needs gcloud ADC
```

CI also runs `ruff`, `mypy` and a `pip-audit` of the pinned dependencies in `uv.lock`.
