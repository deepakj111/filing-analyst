# Roadmap

What was built, in order, and what comes next. Each step ended in a pull request with its results and decisions written up. The plans as first written are in this file's git history.

| Step | Finished | What it found | Decisions |
|---|---|---|---|
| v1, abandoned | 2026-11 | Its benchmark was invalid: answers were cached across settings | D-001, [postmortem](V1_POSTMORTEM.md) |
| 1. v2: cited answers about one filing (`v2.0`) | 2026-12-01 | FinanceBench test 0.91, the same as with the gold pages given. Reading the whole filing adds 0.03, not significant, at 8 times the cost | D-005 to D-030 |
| 2. A test set for multi-filing questions | 2026-12-02 | 296 questions with answers built from XBRL or filing text by program | D-032 |
| 3. Tools and the baseline | 2026-12-02 | The pipeline scores 0.94 on dev; what it misses spans several companies | D-033, D-034 |
| 4. One agent with tools | 2026-12-03 | XBRL and search both kept; reading whole sections dropped | D-035 |
| 5. Agent techniques, one at a time | 2026-12-06 | Verifier, workers per company and critic kept; planning first dropped | D-036 |
| 6. Freeze, and one test run | 2026-12-07 | 0.995 against 0.934. On outside questions, 47.2 of 100 | D-037, D-038 |
| 7. API, pages, replay, load test | 2026-12-08 | 188 of 196 answers replay exactly; one process per container | D-039 to D-043 |
| 8. Checks on the claims | 2026-12-11 | The numeric gold is in the agent's own store; 40 answers keep an unconfirmed amount; the exact scorer was wrong | D-044 to D-049 |
| 9. Two missing baselines, and a public demo | 2026-12-22 | A plain query matches the agent on forms; context per company explains most of the agent's gain | D-050 to D-053 |

## Next

In this order, each under a rule written before it runs:

1. **Rebuild from the cheaper baseline.** One call with a context per company, plus the verifier. Steps, workers and the critic return only where they earn their cost (D-051).
2. **A test set the tools can't look up:** figures in the filing text that XBRL doesn't tag, on companies not used so far (D-044).
3. **A verifier that reads percentages and periods,** and falls back when a revision still fails (D-048).
4. **A "declined" status set by the model,** not read from its answer (D-045).
5. **A larger step limit on questions like the Finance Agent Benchmark's,** where 20 of 27 answers stopped at 6 (D-038).

Not planned: change detection between filings and one-page briefs (cut in D-032 and D-039), more agent roles, a vector database.
