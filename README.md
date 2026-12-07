# filing-analyst

Question answering over SEC 10-K and 10-Q filings, with retrieval that cites its sources and an evaluation you can reproduce.

> **Status: rebuild in progress.** The first version is preserved under the
> [`v1-prototype`](https://github.com/deepakj111/filing-analyst/tree/v1-prototype) tag.
> [`docs/V1_POSTMORTEM.md`](docs/V1_POSTMORTEM.md) explains why it was rebuilt: its
> benchmark turned out to be invalid, and it had grown larger than it could justify.
>
> **v2 is done** (tag `v2.0`): cited answers about one filing, described below, with its
> test split run once. **In progress:** analyst research across companies and years. An
> agent answers with tools (XBRL facts, filing search, a calculator), and a verifier,
> per-company workers and a critic are each kept only by a rule written before their run
> (D-031 to D-036). Its held-out test result is below (D-037), with the public Finance
> Agent Benchmark questions as an outside reference (D-038). The product surface is in
> progress (step 7 of [`docs/ROADMAP.md`](docs/ROADMAP.md)): the API and the pages run the
> final agent and replay its test answers (D-039). What it is for and why each
> component exists:
> [`docs/PRODUCT.md`](docs/PRODUCT.md).

## Agent results: analyst test split (run once)

196 held-out questions over 10-Ks and earnings releases of 33 companies: single figures, trends, ratios, peer comparisons, screens, earnings releases, narrative, unanswerable and false-premise questions. No question or gold answer is written by a model or by hand: gold comes from XBRL or the filing text by program, and narrative candidates must also pass a model review (D-032). The setup was frozen and committed before the run (D-037). Judged by `gemini-3.1-pro-preview`, with 95% bootstrap intervals; cost is a high estimate from list prices.

| Setting | Correct | Cost per 100 questions | Median latency |
|---|---|---|---|
| v2 pipeline (retrieval, one call) | 0.934 (0.898–0.969) | $2 | 6 s |
| Oracle (gold evidence pages given) | 0.980 (0.959–0.995) | $2 | 6 s |
| Single agent with verifier | 0.985 (0.969–1.000) | $8 | 35 s |
| **Final agent:** per-company workers, verifier, critic | **0.995 (0.985–1.000)** | $16 | 46 s |

- Against the pipeline: +5.6 points (paired 95% interval +2.6 to +8.7), 11 wins and no losses, p = 0.001. All the wins are questions spanning several companies, where the pipeline declines.
- Against the single agent: 2 wins, no losses, not significant. The gain is confined to the 26 questions the orchestrator split by company.
- The one miss is a gold error found in review (EOG's capital expenditures take only one of two lines). It is listed, not edited, and raw accuracy is the headline.
- The set is built by the same code as the development sets, so this is a held-out split, not an outside benchmark.

## Outside reference: Finance Agent Benchmark public questions (run once)

The 27 public questions of the [Finance Agent Benchmark](https://huggingface.co/datasets/vals-ai/finance_agent) (Vals AI, v2.1): analyst tasks over 41 companies, most outside the corpus above, each graded by a rubric of weighted criteria. The frozen final agent's orchestrator, verifier, critic, model and 6-step limit ran unchanged. Its tools reach any company on EDGAR as it stood on 2026-03-31, and its system prompt was adapted to them: a fixed date, where filings hold earnings releases and deal news, and a rule to decline the price parts of a question (D-038). It has no stock-price or web-search tool. Each answer is graded against its rubric by `gemini-3.1-pro-preview`.

| Questions | Score (0–100) | All must-pass criteria met |
|---|---|---|
| All 27 | 47.2 (33.5–60.9) | 9 of 27 |
| 20 that need no stock price | 52.3 (34.9–68.9) | 9 of 20 |
| 7 that need a stock price | 32.8 (20.2–42.9) | 0 of 7 |

- **This is a reference, not a benchmark score.** The benchmark's grader is not public, the leaderboard uses a private test set, and 27 questions give wide intervals.
- **The 6-step limit, chosen on the analyst set, decides most of it.** 20 answers stopped there. Questions split by company (6 steps per worker) average 63; those one agent answers average 34.
- **Two answers came back empty** at the step limit. The product will treat such an answer as no answer (step 7).
- About $29 per 100 questions to generate; median 2 minutes per question.
- The dataset has no license, so the repo holds the answers and verdicts but not the questions or rubrics.

## What v2 is

- **Corpora**
  - The [FinanceBench](https://github.com/patronus-ai/financebench) open sample: 150 questions over public-company filings. This is the external benchmark.
  - A small set over recent EDGAR 10-Ks for NVDA, WMT, NFLX and UNH. Numeric questions take their gold answers from SEC XBRL. Narrative and unanswerable candidates are grounded in verbatim quotes and pass mechanical checks against the filing. A third-model review passed 16 of 18, and only those enter the eval. None are hand-verified (D-024).
- **Pipeline**
  - Parse filings (PDF and EDGAR HTML), keeping page numbers so answers can cite pages.
  - Dense retrieval, routed to the filings of the company and fiscal year a question names. Hybrid BM25 search and open cross-encoder reranking were tested and rejected.
  - Generate answers with page-level citations, and decline when the filings don't support an answer.
  - SEC's XBRL `companyfacts` API supplies exact gold values for the EDGAR numeric questions. It isn't yet a tool the pipeline answers with: retrieval already gets all 32 right.
- **Evaluation**
  - Retrieval scored against gold evidence pages.
  - Answers scored by an LLM judge, checked by cross-model agreement (κ 0.94 on 52 dev answers, labelled by a second Gemini model, so errors the two share would go unseen). On the EDGAR numeric set, it also agrees with exact XBRL scores on all 96 answers (D-024). No answer there had a wrong number, so this doesn't yet show it catches one.
  - On the 16 machine-verified narrative, unanswerable and false-premise questions, retrieval answers all 16 (one run; a one-sided 95% lower bound of about 0.83) and closed-book none of the 11 narrative ones. The oracle scores 15/16 because two unanswerable questions have no evidence page to give it ([`docs/DATA_AND_EVAL.md`](docs/DATA_AND_EVAL.md)).
  - All 150 FinanceBench gold answers checked by a third model, missed or not, flags only: 34 flagged, mostly completeness and definitions; 3 contradicted by the filing, one of them new (D-029).
  - Baselines: closed-book, oracle evidence, and long context (the whole filing). On test, retrieval matches the oracle (0.91), and long context's +0.03 isn't significant at about 8x the generation cost (D-030).
  - Every component is kept only if an ablation shows it helps.

## Retrieval results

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

## Answer results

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

**Dev split (51 questions)**, which guided every decision, so these numbers are optimistic:

| Dev split (n=51) | Correct | Declined |
|---|---|---|
| Closed-book | 0.59 [0.45, 0.73] | 0.20 |
| Oracle | 0.94 [0.86, 1.00] | 0.02 |
| Retrieval, 2,000 words | 0.88 [0.78, 0.96] | 0.06 |
| Retrieval, 4,000 words | 0.92 [0.84, 0.98] | 0.04 |
| **Retrieval, 4,000 words + abbreviation expansion** (final) | **0.94** [0.86, 1.00] | 0.02 |
| Long context | 0.96 [0.90, 1.00] | 0.02 |

On dev, turning thinking off or raising its budget didn't pass its rule (D-030). Judged against corrected gold for the three disputed dev questions, retrieval at 4,000 words goes from 0.92 to 0.96 and the oracle from 0.94 to 0.98. Raw accuracy is the headline, because only the misses were reviewed for gold errors (DATA_AND_EVAL).

On the EDGAR numeric set (32 questions on fiscal 2023–26 10-Ks), retrieval gets 32/32 and closed-book 5/32, all of those 5 on the older filings.

What the system searches, which questions it's tested on and how each answer is scored, with every count and result linked to a committed file, is on one page: [`docs/DATA_AND_EVAL.md`](docs/DATA_AND_EVAL.md).

Raw per-question results are under [`evals/results/`](evals/results/).

## Run it

```bash
docker compose up --build    # then open http://localhost:8501
```

The pages ask the API, which runs the final agent exactly as it was tested (D-037, D-039):
- **Ask** takes any question about the 33 covered companies;
- **Compare** asks which of a few companies had the highest or lowest value of a ratio in a fiscal year;
- **Screen** asks which of a list of companies saw a ratio fall from one fiscal year to the next.

Compare and Screen write their question in the analyst set's own wording. Every answer comes with:
- its status: answered, declined, or no answer (never an empty one);
- the cited pages, each linked to the filing on EDGAR, and the cited XBRL facts;
- the calculations;
- what the verifier and the critic found;
- steps, tokens, an estimated cost, and the trace.

By default the stack runs in **replay mode**: answers come from the response cache, with no cloud credentials. Only the evaluated questions are served, which the pages list: 188 of the 196 analyst test questions. The other 8 had a model turn the cache did not store at the time (D-039). Live answers from Vertex AI use `compose.live.yaml`, which mounts gcloud application-default credentials.

To check that the API answers exactly as the evaluation did, run this against the running stack. It checks every analyst test question: the 188 must be identical in answer, cited pages and cited facts, and the 8 must return 503 ([`replay_analyst_test_final_http.json`](evals/results/api/replay_analyst_test_final_http.json)). Without `--url`, it starts the API in-process.

```bash
uv run python -m filing_analyst.evals.api_replay analyst_test final --url http://localhost:8000
```

Both need the analyst corpus under `data/`:
- `python -m filing_analyst.datasets.analyst_filings fetch`, then `... analyst_filings exhibits` and `... analyst_releases fetch`, download the 10-Ks and earnings releases from EDGAR (set `SEC_USER_AGENT`).
- `python -m filing_analyst.tools.facts load --analyst-set` loads the XBRL facts store.
- Replay also needs the response cache, which the eval runs wrote and which is not in the repository. Without it, use live mode.

```bash
curl -s localhost:8000/compare -H 'content-type: application/json' \
  -d '{"tickers": ["MSFT", "ORCL", "CRM"], "ratio": "operating_margin", "fiscal_year": 2025}'
```

`GET /examples` lists every evaluated question with the request body that asks it. `GET /companies` and `GET /metrics` list what `/compare` and `/screen` accept.

**Load.** In replay mode, one API process answers a single client in 49 ms at the median and levels off at 14 to 17 requests a second. Every response stayed identical to the evaluation at up to 32 clients at once ([`load_one_process_after.json`](evals/results/api/load_one_process_after.json), D-040). The load test also found that every XBRL query reopened the facts database; opening it once per process cut the median from 174 ms. Live, the model sets the pace: 45 s of model time and about $0.16 per question on the final run. [`docs/SCALING.md`](docs/SCALING.md) covers what changes for many users and for all of EDGAR.

```bash
uv run python -m filing_analyst.evals.load_test --url http://localhost:8000 --label mine
```

## Development

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync                      # create .venv from uv.lock
uv run pre-commit install    # fast checks on each commit
uv run pytest                # unit tests (no API calls)
uv run pytest -m live        # one real Vertex AI call per model; needs gcloud ADC
```

CI also runs `ruff`, `mypy` and a `pip-audit` of the pinned dependencies in `uv.lock`.
