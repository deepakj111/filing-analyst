# Scaling

What one container serves today, what limits it, and what would change for many users, or for all of EDGAR instead of 33 companies.

- **Measured** figures come from:
  - the load test of D-040, run on one laptop (AMD Ryzen 5 5600H, 12 logical cores, 7.1 GB, WSL2);
  - the final run's records for the 196 analyst test questions (D-037).
- **Estimated** figures are marked as estimates, with the arithmetic shown.

## What one container serves

### Replay mode (the demo): measured

One `uvicorn` process serves the 188 replayable test questions from the response cache. Every response under load matched the evaluation exactly ([`load_one_process_after.json`](../evals/results/api/load_one_process_after.json)).

| Clients at once | Requests/s | p50 | p95 | p99 |
|---|---|---|---|---|
| 1 | 13.7 | 49 ms | 199 ms | 503 ms |
| 2 | 17.0 | 79 ms | 317 ms | 558 ms |
| 4 | 16.3 | 187 ms | 554 ms | 927 ms |
| 8 | 14.9 | 437 ms | 995 ms | 1.80 s |
| 16 | 15.5 | 905 ms | 1.77 s | 2.77 s |
| 32 | 14.2 | 1.92 s | 3.54 s | 5.16 s |

- **The ceiling is 14 to 17 requests a second.** Past 2 clients, only the wait grows.
- **Each request is about 60 to 70 ms of Python work, and one process runs it one thread at a time.** A replayed answer still runs:
  - the agent loop;
  - the XBRL queries;
  - the filing search;
  - the verifier;
  - the response building.

  It skips only the model.
- **Resident memory is 1.6 GB.** This covers filing pages and search indexes loaded on first use, plus DuckDB's buffers.
- **The load test found and removed one cost.** Each facts query opened the DuckDB file again, which took about 19 ms of every 25 ms query. Opening it once per process cut the single-client median from 174 ms to 49 ms ([`load_one_process_before.json`](../evals/results/api/load_one_process_before.json), D-040).

**Four workers in one container failed 7 of 9 runs** (D-040).
- Workers stall for seconds at a time, for a reason not yet found.
- With uvicorn's default 5-second health check, its supervisor killed a stalled worker, and the requests in flight were dropped.
- With the check raised to 60 s, no worker was killed, but a stalled worker's facts query passed its 10-second limit. Requests then returned 500 or 503. The 500s came from the verifier's fact look-up; since D-041 a time-out there leaves the figure unconfirmed instead of failing the request.
- Four workers held 3.7 to 5.0 GB resident, and their throughput varied too much between runs to claim a gain.
- So the image runs one process, and capacity comes from more containers.

### Live mode: from the final run's records

A live question is different work. The agent calls the model a median of 8 times (p95 26), and a question about several companies runs one agent per company in parallel.

| Per question | Median | p95 | Max |
|---|---|---|---|
| Model time (critical path) | 45 s | 174 s | 396 s |
| Input tokens | 43k | 209k | 963k |
| Output tokens | 2.3k | 13.7k | 48k |
| Estimated cost | $0.09 | $0.41 | $1.84 |

- **By question type:**
  - one company: 31 s median, $0.06 on average;
  - a peer comparison: 142 s and $0.33;
  - a screen: 150 s and $1.39.
- **How cost is estimated.** It is tokens times the list prices in the code ($1.50 and $9.00 per million input and output tokens, `gemini-3.8-flash`). The mean is $0.16 a question.
- **Model time** is the recorded time of the calls on the critical path. It leaves out tool time and any wait for a rate limit.

**Estimate.** The API runs at most `max_concurrency` = 2 questions at once per process. One container therefore finishes about 2 questions per 63 s of mean model time, roughly 110 an hour. Live, a container uses a small share of its CPU. The model provider sets the pace.

## What limits live serving, in order

1. **The provider's quota.** Vertex AI limits requests and tokens per minute for each project and region. **Estimate:** at the mean of 79k input tokens and 11 calls per question, 10 questions a minute need about 0.8M input tokens and 110 requests a minute. A peer comparison of 12 companies starts 12 agents at once. The evaluation runs used `max_concurrency` 2 (the default).
2. **The concurrency cap is per process.** Ten containers allow ten times the cap, and they all draw on one project's quota. Many containers need a shared limiter in front of the model. That could be a token bucket in Redis, or a queue drained by a fixed pool of workers that respects the quota. The per-company agents inside one question are not counted against the cap (D-036), and a shared limiter would have to count them.
3. **Requests take minutes.** A question holds its HTTP request open for 45 s at the median and up to 7 minutes. Load balancers and browsers often close idle connections well before that. For many users, the API becomes a job:
   - `POST` returns an id;
   - the steps stream back as they happen (server-sent events);
   - the answer is fetched when it is done.

   The trace is already recorded step by step, so the steps exist to stream.
4. **Cost per user.** At about $0.16 a question, and $1.39 for a screen, an open service needs per-user quotas. The response cache makes a repeated request free, but only a byte-identical one:
   - `/compare` and `/screen` write a fixed wording, so repeats of them hit the cache;
   - free-text questions rarely repeat word for word.

## Many users

- **The API holds no session state.** Containers can be added behind a load balancer, each with the corpus files mounted read-only.
- **The response cache is one SQLite file per container, read through one lock.** That suits one process. Several containers writing live answers would share a store with the same exact keys, such as Postgres or Redis. The demo's share of the cache is small: the final run's namespace is 2,411 cached turns, about 4 MB.
- **Not built:**
  - **Authentication and per-user limits.** v1's sessions were removed because they had no authentication (V1_POSTMORTEM).
  - **Metrics.** The logs record counts and tool names only, never question text: one line per live model call, tool call and check, and one per answer. Every response already carries what a dashboard would plot: model time, tokens, cost, the reason the run stopped, figures the verifier couldn't confirm, and critic revisions.
- **One setting to apply first:** `OPENBLAS_NUM_THREADS=1`. NumPy's default starts a thread per core for each vector search. In D-040, one thread cut the server's CPU per request from 195 ms to 99 ms, at the same latency ([`load_one_process_openblas1.json`](../evals/results/api/load_one_process_openblas1.json)). It wasn't applied there, because D-040 allowed one change.

## All of EDGAR instead of 33 companies

Measured on the analyst corpus: 33 companies and 144 filings (111 10-Ks and 33 earnings releases), with 13,640 pages.

| Store | For 33 companies | Per unit | **Estimate** for 1,000 companies, 4 years of 10-Ks |
|---|---|---|---|
| XBRL facts (DuckDB), every year a company reported | 1.0M rows, 27 MB | ~30k rows, 0.8 MB per company | ~30M rows, ~0.8 GB |
| Search indexes (133 built) | 37,824 chunks, 215 MB | ~280 chunks, 1.6 MB per filing | ~1.1M chunks, ~6.5 GB |

- **Search does not grow with the corpus.** The agent searches one named filing at a time, about 280 chunks by brute force. It never searches across the corpus, so no global vector index is needed. Indexes load on first use and stay in a per-process cache.
- **The facts store stays one file.** A read-only copy goes with each container. At about 30M rows, sorting the table by company and concept when it is loaded would let DuckDB skip most of it for the filtered queries the agent writes. This is an estimate, not measured.
- **Ingest on demand rather than all at once.** The Finance Agent Benchmark run (D-038) already used tools that cover all of EDGAR:
  - a filing is fetched from EDGAR the first time a question needs it;
  - a company's facts are loaded the first time it is asked about.

  At scale, add:
  - a queue that follows EDGAR's daily filing index, so new 10-Ks are parsed, chunked and embedded before anyone asks;
  - a refresh of a company's facts when it files.
- **SEC's fair-access limit** (10 requests per second, which the EDGAR client keeps under) caps how fast filings can be fetched. A full backfill is a batch job, not something to do at question time.
- **The evaluation does not scale on its own.** The analyst set's gold is built from XBRL for 33 companies (D-032). More companies would need the same builder run on them, and new test questions answered once, before any claim about accuracy on them.

## Known limits of the live path

- **No wall-clock limit per question.** Steps and tokens are bounded, and each model call and facts query has a time limit, but a question can still take minutes (the longest took 396 s of model time).
- **The verifier doesn't read amounts written with "trillion"** or with the minus sign before the dollar sign. Changing how it reads amounts would change what is sent back to the model, and the tested answers would no longer replay. It belongs in the next frozen version.

## What would change first

1. Live questions as jobs, with the steps streamed.
2. A shared limiter against the model provider's quota, counting each per-company agent.
3. A shared response cache.
4. `OPENBLAS_NUM_THREADS=1` for compose as well (measured: half the CPU, same latency). The public demo's image already sets it (D-053).
5. Several workers per container, only once the stall in D-040 is found.
6. Larger output limits for the critic and the combining agent (D-038, D-039), measured against a rule written first.
