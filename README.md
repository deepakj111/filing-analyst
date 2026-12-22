# filing-analyst

[![CI](https://github.com/deepakj111/filing-analyst/actions/workflows/ci.yml/badge.svg)](https://github.com/deepakj111/filing-analyst/actions/workflows/ci.yml)

Answers questions across companies' SEC filings, shows the source and the arithmetic behind its figures, and lists the dollar amounts it could not confirm.

**[Try the demo](https://filing-analyst-2zeu2ayipq-el.a.run.app)** (no sign-in; the first visit after a quiet spell takes up to a minute to start)

US public companies file annual reports (10-Ks) of a hundred pages or more. An analyst comparing three companies' margins opens three of them, finds the right year in each, copies the figures and does the arithmetic. In a [published benchmark](https://arxiv.org/abs/2508.00828), experts took 16.8 minutes on average to answer a question of this kind. This project answers such questions for 33 companies, and measures how often it is right.

![The Compare page answering which of Microsoft, Oracle and Salesforce had the highest operating margin in fiscal 2025](docs/img/demo.gif)

## What was found

- **The agent beats a retrieval pipeline, but mostly because it had more context.** On 196 held-out questions, run once, it wins 11 and loses none: 0.995 correct against 0.934. All 11 span several companies, where the pipeline had to fit every company into one 4,000-word context. Given 4,000 words per company, one model call answers 57 of 60 harder development questions, against the agent's 59, at a seventh of the cost ([D-051](docs/DECISIONS.md#d-051-is-the-gain-the-agent-or-the-context)).
- **For a ratio of reported figures, no model is needed.** A plain query over SEC's structured data matches the agent on all 26 comparison and screening questions, in about 10 ms (D-050). The Compare and Screen pages show that table first.
- **0.995 is not a claim about hard questions.** Most of the numeric answers come from the same structured data the agent can query, so the score shows that it finds and combines the right rows (D-044). On 27 public questions graded by rubrics people wrote, it scores **47.2 of 100**. The benchmark's [leaderboard](https://www.vals.ai/benchmarks/fabv2-1), on private questions with its own grader, had the same model at 65.8 in November 2026.

## Limits

- 33 companies, fiscal 2023 to 2026. The demo replays the answers that were evaluated; only the Compare and Screen tables take any selection.
- 40 of the 196 test answers keep at least one amount that nothing they cite confirms. The page lists them. Percentages and fiscal periods are not checked (D-048).
- An answer marked correct can still hold a wrong figure beside the right conclusion. One was found by reading: a prior year's revenue ([error analysis](docs/ERROR_ANALYSIS.md#analyst-test-split-the-agents-misses-d-037)).
- Test questions are built from templates by program and verified by program. No finance professional has reviewed them, and nobody outside the project has used the system.
- It is not investment advice, and it is not a compliance-ready product: [what an adopter would still need](docs/PRODUCT.md#using-it-in-a-regulated-firm).

## What it does

| Page and endpoint | What it answers |
|---|---|
| **Ask** (`POST /ask`) | A figure, a trend, a ratio, a reason given in the filing, an earnings release |
| **Compare** (`POST /ratios`, `POST /compare`) | Which of a few companies had the highest or lowest ratio in a fiscal year: the table, then the agent's cited answer |
| **Screen** (`POST /ratios`, `POST /screen`) | Which of up to 12 companies saw a ratio fall from one year to the next |

Each answer comes with the cited pages and XBRL facts linked to EDGAR, the calculations, the amounts the check could not confirm, and its cost and trace. XBRL is the tagged, machine-readable form of the figures in a filing.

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

- **Search** is dense retrieval over 256-word chunks of one filing. BM25, hybrid search and two small rerankers were tried and ranked financial tables worse. There is no vector database: a filing is about 280 chunks.
- **The verifier is a program, not a model.** It looks for each amount on the cited page or in the cited fact. What fails goes back to the model once.
- **The model** is `gemini-3.8-flash` on Vertex AI. Every call is cached by its full request, which is how 188 of the 196 test answers replay exactly without credentials.

## Results

The analyst test split, run once on a setup committed beforehand, judged by `gemini-3.1-pro-preview`, with exact 95% intervals ([run](evals/results/compare/analyst_test.json), [intervals](evals/results/intervals/analyst_test.json)). Cost is a high estimate from list prices.

| Setting | Correct | Cost per 100 questions | Median latency |
|---|---|---|---|
| Pipeline: retrieval, one call | 0.934 (0.889–0.964) | $2 | 6 s |
| Oracle: given the right pages | 0.980 (0.949–0.994) | $2 | 6 s |
| Single agent with verifier | 0.985 (0.956–0.997) | $8 | 35 s |
| **Served agent:** worker per company, verifier, critic | **0.995 (0.972–1.000)** | $16 | 46 s |

- **Against the pipeline:** +5.6 points (paired 95% interval +2.6 to +8.7) on 195 questions; one with a known error in its reference answer is left out. Against the single agent: 2 wins, no losses, not significant.
- **Outside reference:** 47.2 of 100 (33.5–60.9) on the public questions of the Finance Agent Benchmark, with 9 of 27 meeting every required criterion. The agent has no price tool, which 7 questions need. 20 answers stopped at the 6-step limit, the likeliest main cause; a larger limit was not tested (D-038).
- **Retrieval alone:** on the 99 FinanceBench test questions, 0.91, the same as with the gold pages given, against 0.53 with no documents (D-030).

How the sets are built and scored: [`docs/DATA_AND_EVAL.md`](docs/DATA_AND_EVAL.md).

## Run it

Needs git, [uv](https://docs.astral.sh/uv/) and about 1 GB of disk. No cloud account.

```bash
git clone https://github.com/deepakj111/filing-analyst && cd filing-analyst
uv run python -m filing_analyst.evals.replay_bundle fetch   # 181 MB, into data/
docker compose up --build                                   # then open http://localhost:8501
```

Without Docker, after the fetch, in two terminals:

```bash
uv sync --extra ui
FILING_ANALYST_API_OFFLINE=true FILING_ANALYST_API_NAMESPACE=answers:analyst_test:agent_verify:r0 \
  uv run --extra ui uvicorn filing_analyst.api:app
```

```bash
uv run --extra ui streamlit run src/filing_analyst/ui.py
```

To check that the API returns exactly the evaluated answers (expected: 188 identical, 8 not replayable):

```bash
uv run python -m filing_analyst.evals.api_replay analyst_test final --url http://localhost:8000 --label local
```

**Live answers** need a Google Cloud project with Vertex AI and application-default credentials. Copy `.env.example` to `.env`, set `SEC_USER_AGENT` (SEC requires a contact in it), and add `-f compose.yaml -f compose.live.yaml`. To deploy the replay demo: [`deploy/cloud_run.sh`](deploy/cloud_run.sh) (D-053).

## Documents

- [`DECISIONS.md`](docs/DECISIONS.md): 53 decisions, each with its rule written before the run. Start with the index.
- [`PRODUCT.md`](docs/PRODUCT.md): the problem and its evidence, related work, what it would cost, use in a regulated firm.
- [`DATA_AND_EVAL.md`](docs/DATA_AND_EVAL.md) and [`ERROR_ANALYSIS.md`](docs/ERROR_ANALYSIS.md): the sets, the scoring, every result and every miss.
- [`SCALING.md`](docs/SCALING.md): the load test, and what changes for many users.
- [`WALKTHROUGH.md`](docs/WALKTHROUGH.md): the demo, step by step. [`ROADMAP.md`](docs/ROADMAP.md): what was built when, and what is next.
- [`V1_POSTMORTEM.md`](docs/V1_POSTMORTEM.md): the first version, and why its benchmark was invalid. [`experiments/`](experiments/README.md): what failed its rule.

## Development

```bash
uv sync --extra ui
uv run pre-commit install    # fast checks on each commit
uv run pytest                # no API calls
```

CI also runs `ruff`, `mypy` and `pip-audit`.

## Licence and data

The code is under the [MIT licence](LICENSE). The data is not:

- **FinanceBench** (Patronus AI, [paper](https://arxiv.org/abs/2311.11944), [dataset](https://huggingface.co/datasets/PatronusAI/financebench)) is under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Answer files under `evals/results` repeat its questions and reference answers; model answers and labels were added. Those files are for non-commercial use.
- **Finance Agent Benchmark** (Vals AI): its questions and rubrics are not in this repository, only answers and verdicts.
- **Filings and XBRL facts** come from SEC EDGAR. This project is not affiliated with the SEC or any company shown.
