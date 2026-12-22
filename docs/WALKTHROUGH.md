# Walkthrough: the demo, step by step

A tour of about five minutes, in replay mode: each of the agent's answers comes from the evaluation's response cache, so it is the one that was scored on the analyst test split (D-037, D-039). The question ids are rows of [`analyst_test/final`](../evals/results/answers/analyst_test/final/answers.jsonl). Four of the questions are buttons on the Ask page.

## Before recording

1. Fetch the replay bundle into `data/`, if it is not there (see "Run it" in the [README](../README.md)):
   ```bash
   uv run python -m filing_analyst.evals.replay_bundle fetch
   ```
2. Start the stack and wait for the API's health check:
   ```bash
   docker compose up --build
   ```
3. Open http://localhost:8501. The sidebar should say "33 companies" with the filing count, and show the replay-mode note.
4. Optionally, in a second terminal, confirm the stack serves the evaluation's answers before recording:
   ```bash
   uv run python -m filing_analyst.evals.api_replay analyst_test final --url http://localhost:8000
   ```
   Expected: 188 identical, 8 unreplayable as expected.

## 1. What it is (20 s)

On the home page: a research assistant over SEC filings. An agent queries XBRL figures, searches the 10-Ks and earnings releases, computes with a calculator, and cites every figure. A verifier checks each amount against what the answer cites; a critic reviews the answer. Everything on screen is replayed from the scored test run.

## 2. A ratio, with the arithmetic shown (45 s)

**Ask** tab, the first button, or pick from "Evaluated questions": *What was Oracle's operating margin (operating income as a percentage of total revenue) for fiscal 2025? Round to one decimal place.* (`analyst_ratio_010`).

Point out:
- the answer, 30.8%, with Oracle's fiscal year end (May 31, 2025): fiscal years are the company's own;
- the **XBRL facts cited** table: operating income and revenue as stored, each with its period end and a link to the filing;
- the **Calculations** table: `operating_income / total_revenues * 100`, with its inputs, computed by the calculator, not by the model;
- the verifier line: 4 of 4 figures found in what the answer cites; the critic accepted the answer;
- the caption: steps, tool calls, tokens, estimated cost, and "replayed from the cache".

## 3. An explanation from the filing text (40 s)

**Ask**: *According to Alphabet's fiscal 2024 10-K, what was the main reason Google Network revenues decreased compared with the prior year?* (`analyst_narrative_012`).

Point out:
- XBRL has no explanations, so the agent used `search_filing` on the 10-K: the reason (Google Ad Manager and AdMob) comes from MD&A;
- **Cited pages**: open one to show the page text, and the link to the filing on EDGAR.

## 4. A false premise (30 s)

**Ask**: *Why did Costco's total revenue decline from fiscal 2024 to fiscal 2025?* (`analyst_false_premise_002`).

Point out:
- it says the premise is wrong (revenue rose about 8%) and gives both years' figures, instead of inventing a reason;
- the verifier line: two figures, $20,782 million and $495 million, are not found on any cited page or fact. They were sent back to the model once, and stayed: they are differences the model computed, and the first is in the calculations table (`rev_2025 - rev_2024`). The page says so: a computed figure is not counted as found.

## 5. Something the filings don't report (20 s)

**Ask**: *What was Netflix's inventory turnover for fiscal 2025?* (`analyst_unanswerable_003`).

Point out: it says inventory turnover can't be calculated because Netflix reports no inventory, and gives the balance-sheet figures it checked, all 10 of them found by the verifier. It doesn't make up a ratio. The verifier line also lists "$0" as too round to check by matching: it is one of the 10 found, but a figure that round can match a page by chance, so that match shows little (D-046).

The page shows no "declined" banner here: the agent set its own `answerable` flag to true, as it did on 8 of the 9 unanswerable test questions (D-043). Say so if asked; the answer itself declines.

## 6. A peer comparison, split by company (60 s)

**Compare** tab, pick: Microsoft, Oracle and Salesforce, operating margin, fiscal 2025, highest (`analyst_peer_004`). The table appears at once: each company's margin, inputs and year end, computed from XBRL with no model. Then **Ask the agent for a cited answer**.

Point out:
- the caption: "split by company: …". Each company got its own worker with its own 6 steps, run in parallel, and a combining agent compared their reports;
- the calculations table: each worker's margin, labelled with its company, then the combining agent's own comparison;
- 22 steps in all across the workers, and about $0.27 of model cost;
- each company's fiscal year end is stated, since they differ;
- the table already had the answer. For a ratio of tagged figures the agent adds citations and wording, not accuracy (D-050). Its 11 wins over the pipeline on test are all on this kind of question, and most of that gain is context, not agents (D-051).

## 7. A screen (40 s)

**Screen** tab, pick the eight-company question on capital expenditures as a percentage of revenue, fiscal 2023 to 2024 (`analyst_screen_005`). The table comes first here too; then ask the agent.

Point out:
- eight workers, one per company, 54 steps in all, about $1.00 of model cost: the most expensive kind of question;
- the verifier at work: the first combined answer had 12 figures nothing it cited held, written in a shorthand like `$45,754M`. They went back to the model once; in the answer shown, all 32 figures are found;
- the answer is a set (Nike, Oracle, Salesforce, Target), and its gold is the same set computed from XBRL by program.

## 8. An earnings release (20 s)

**Ask**: *According to Microsoft's earnings release for the first quarter of fiscal 2027, what was its total revenue for the quarter?* (`analyst_release_003`).

Point out: releases come weeks before the 10-Q and have no XBRL statements, so the cited pages are the 8-K exhibit, found with `search_filing`. Four steps, about $0.04.

## 9. The trace, and what replay means (30 s)

- Open **Trace** on any answer: every model turn and tool call, with arguments, result size and latency.
- Type a new question of your own in **Ask**. In replay mode the page says it has no answer to replay, and the API returns a 503. Live mode (`compose.live.yaml`) answers anything, with Vertex AI credentials.

## 10. Close (20 s)

The README's findings: 11 wins and no losses against the pipeline on 196 held-out questions, most of it explained by context per company (D-051); a plain query matching the agent on comparisons (D-050); 47.2 of 100 on the public Finance Agent Benchmark questions; and the limits, starting with the 40 answers that keep an unconfirmed amount.
