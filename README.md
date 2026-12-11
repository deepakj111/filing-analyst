# filing-analyst

- **Built:** a research agent for the SEC filings of 33 companies. It queries XBRL facts, searches the filings, computes with a calculator, and cites every figure to a filing page or an XBRL fact. A question about several companies gets one worker per company. Before an answer is returned, a program checks each amount against what it cites and sends the ones it can't confirm back to the model once.
- **Found:** its gain over a retrieval pipeline comes entirely from questions spanning several companies (D-037). On a public benchmark graded by human-written rubrics, the harder test, 20 of 27 answers stop at its 6-step limit (D-038).
- **Next:** a test set whose gold the tools can't read, such as figures in the filing text that XBRL doesn't tag (D-044), and a "declined" status set by the model instead of read from its answer (D-045).

![The Compare page answering which of Microsoft, Oracle and Salesforce had the highest operating margin in fiscal 2025](docs/img/demo.gif)

*A replayed test question: one worker per company, each figure checked against its citations, and the calculations behind each margin ([walkthrough](docs/WALKTHROUGH.md)).*

- **Against a retrieval pipeline,** on 196 held-out analyst questions run once: +5.6 points (paired 95% interval +2.6 to +8.7), 11 questions won and none lost (D-037).
- **Outside reference:** 47.2 of 100 on the 27 public questions of the Finance Agent Benchmark, graded by rubrics people wrote (D-038).
- **Overall accuracy is near the ceiling, and mostly lookup:** 0.995 (exact 95% interval 0.972–1.000), against 0.934 for the pipeline. The numeric gold comes from the same XBRL facts the agent queries, so this shows it finds and combines the right rows, not that it reads them from text (D-044, D-049).
- **Retrieval core:** on FinanceBench's test split, retrieval matches the oracle at 0.91 (D-030).

188 of the 196 test answers replay from the response cache, so the stack runs with no cloud credentials ([Run it](#run-it)). Every component was kept only by a rule written before its run, and every result links to a committed run file; the 49 decisions are in [`docs/DECISIONS.md`](docs/DECISIONS.md).

## What it does

| Page and endpoint | What it answers |
|---|---|
| **Ask** (`POST /ask`) | Any question about the 33 covered companies: a figure, a trend, a ratio, an explanation from MD&A, an earnings release |
| **Compare** (`POST /compare`) | Which of a few companies had the highest or lowest value of a ratio in a fiscal year |
| **Screen** (`POST /screen`) | Which of a list of companies saw a ratio fall from one fiscal year to the next |

Each answer comes with its status, the cited pages linked to EDGAR, the cited XBRL facts, the calculations, the figures the verifier could not confirm, the critic's verdict, and its cost and trace. A known gap: the "declined" status comes from the agent's own flag, which it set on only 1 of the 9 unanswerable test questions, though all 9 answers say the figure is not reported (D-043).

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

- **Tools.** `xbrl_facts`: read-only SQL over SEC's XBRL company facts, with each company's own fiscal years. `search_filing`: the v2 retrieval core, dense search over 256-word chunks of one filing. `calculator`: arithmetic with every step recorded.
- **Verifier.** Each amount must appear on a cited page or match a cited fact. The rest go back to the model once, and any still unconfirmed are listed with the answer; 40 of the 196 test answers carry one. It compares values, not periods, and does not read percentages (D-048).
- **Workers and critic.** One worker per company, then a combining agent: on the stress set, 46 to 55 of 60. A critic accepts or revises the answer: 56 to 59 (D-036).
- **Model and limits.** `gemini-3.8-flash` on Vertex AI, with a step limit, a token budget and a time limit per question. Every call is cached by its full request.

## How it is evaluated

At three levels: FinanceBench's open sample for cited answers about one filing; an analyst set built for this (100 dev, 196 test questions) for the agent; and the Finance Agent Benchmark's public questions as an outside reference. Each ablation's keep rule is written in DECISIONS before it runs. Comparisons are paired. A test split runs once, on a setup frozen and committed first. Gold comes from XBRL or the filing text by program, never by hand (D-024, D-032). The sets and the scoring: [`docs/DATA_AND_EVAL.md`](docs/DATA_AND_EVAL.md).

## Results: analyst test split (run once)

Judged by `gemini-3.1-pro-preview`, with exact 95% intervals ([`intervals/analyst_test.json`](evals/results/intervals/analyst_test.json), D-049). Cost is a high estimate from list prices.

| Setting | Correct | Cost per 100 questions | Median latency |
|---|---|---|---|
| v2 pipeline (retrieval, one call) | 0.934 (0.889–0.964) | $2 | 6 s |
| Oracle (gold evidence pages given) | 0.980 (0.949–0.994) | $2 | 6 s |
| Single agent with verifier | 0.985 (0.956–0.997) | $8 | 35 s |
| **Final agent:** per-company workers, verifier, critic | **0.995 (0.972–1.000)** | $16 | 46 s |

- **Against the pipeline:** +5.6 points (+2.6 to +8.7), 11 wins and no losses, p = 0.001, all on peer comparisons and screens, which the pipeline declines. Against the single agent: 2 wins and no losses, not significant.
- **Declines:** all 9 unanswerable questions, and none of the 187 answerable ones (D-043).
- **The one miss** is a gold error found in review. It is listed, not edited.
- **Read with D-044:** on 145 of the 156 questions with XBRL gold, the agent's own queries returned every gold value. On the 40 with text or absence gold, the agent and the pipeline both score 40 of 40 ([`gold_exposure/analyst_test.json`](evals/results/gold_exposure/analyst_test.json)).

## Outside reference: Finance Agent Benchmark (run once)

The 27 public questions of the [Finance Agent Benchmark](https://huggingface.co/datasets/vals-ai/finance_agent) (Vals AI, v2.1): analyst tasks over 41 companies, most outside the corpus, each graded against a weighted rubric by `gemini-3.1-pro-preview`. The frozen agent ran unchanged, with tools over all of EDGAR as it stood on 2026-03-31 and no stock-price tool (D-038).

- **47.2 of 100** (33.5–60.9), with every must-pass criterion met on 9 of 27; 52.3 without the 7 questions that need a stock price.
- **The 6-step limit decides most of it:** 20 answers stopped there. Questions split by company average 63; those one agent answers, 34.
- **A reference, not a leaderboard score:** the leaderboard's grader and test set are private. The dataset has no license, so the repo holds answers and verdicts, not questions.

## The retrieval core (v2, tag `v2.0`)

Before the agent, v2 built cited answers about one filing, now the `search_filing` tool. On FinanceBench's test split, routed retrieval over all 358 filings scores 0.91, the same as an oracle given the gold pages, against 0.53 closed-book (D-030). BM25, hybrid search and rerankers were tried and rejected ([details](docs/DATA_AND_EVAL.md#the-retrieval-core-on-financebench)). The first version, and why its benchmark was invalid: [`docs/V1_POSTMORTEM.md`](docs/V1_POSTMORTEM.md).

## Run it

```bash
uv run python -m filing_analyst.evals.replay_bundle fetch   # 181 MB, into data/
docker compose up --build                                   # then open http://localhost:8501
```

`fetch` downloads the replay bundle from the release `replay-bundle-1`: the filings, their indexes, the XBRL store and the 2,662 cache entries the test answers hit. It checks the SHA-256 against [`evals/replay_bundle.json`](evals/replay_bundle.json) and never overwrites a file in `data/` (D-042). Replay mode needs no cloud credentials and serves the 188 test questions the pages list; the other 8 return 503 (D-039). For live answers, add `compose.live.yaml` (gcloud application-default credentials) and build the corpus from EDGAR: `datasets.analyst_filings fetch` and `exhibits`, `datasets.analyst_releases fetch`, then `tools.facts load --analyst-set`.

To check that the API answers exactly as the evaluation did (it passes on a fresh clone with only the bundle, [`compose run`](evals/results/api/replay_analyst_test_final_http_compose_bundle.json)):

```bash
uv run python -m filing_analyst.evals.api_replay analyst_test final --url http://localhost:8000
```

`GET /examples` lists every evaluated question with its request body. In replay, one API process answers in 49 ms at the median and levels off at 14 to 17 requests a second (D-040); [`docs/SCALING.md`](docs/SCALING.md) covers what changes at scale.

## Documents

- [`PRODUCT.md`](docs/PRODUCT.md): who it is for, and why each component exists.
- [`ROADMAP.md`](docs/ROADMAP.md): the steps from v2 to this, and what each found.
- [`DECISIONS.md`](docs/DECISIONS.md): every choice, its rule written first, and its result.
- [`DATA_AND_EVAL.md`](docs/DATA_AND_EVAL.md): the sets, the scoring, and every result with its run.
- [`ERROR_ANALYSIS.md`](docs/ERROR_ANALYSIS.md): every test miss, tagged with a cause.
- [`SCALING.md`](docs/SCALING.md): the load test, and what changes for many users and all of EDGAR.
- [`WALKTHROUGH.md`](docs/WALKTHROUGH.md): the demo, step by step, in replay mode.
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
