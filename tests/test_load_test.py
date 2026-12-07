"""The load test's runner: closed-loop concurrency, the D-039 check on every response."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx

from filing_analyst.evals.load_test import percentile, run_level, summarize

ROW = {"answer": "Walmart's capex was $26,617 million in fiscal 2026.", "answerable_flag": True,
       "cited_pages": [["WMT_FY2026_10K", 55]], "cited_facts": []}  # fmt: skip
BODY = {"status": "answered", "answer": ROW["answer"],
        "citations": [{"filing": "WMT_FY2026_10K", "page": 56}], "facts": []}  # fmt: skip


def test_percentiles_are_latencies_a_request_had() -> None:
    ms = [float(x) for x in range(100, 0, -1)]
    assert [percentile(ms, q) for q in (50, 95, 99, 100)] == [50.0, 95.0, 99.0, 100.0]
    assert percentile([7.0], 95) == 7.0 and percentile([], 50) is None


def run(handler: Any, n: int, concurrency: int) -> tuple[list[dict[str, Any]], float]:
    examples = [{"id": f"q{i}", "endpoint": "/ask", "request": {"question": f"q{i}"}}
                for i in range(n)]  # fmt: skip
    rows = {e["id"]: ROW for e in examples}

    async def go() -> tuple[list[dict[str, Any]], float]:
        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
            return await run_level(client, examples, rows, concurrency)

    return asyncio.run(go())


def test_each_question_is_sent_once_by_at_most_c_clients_at_a_time() -> None:
    in_flight, most, seen = 0, 0, []

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal in_flight, most
        in_flight += 1
        most = max(most, in_flight)
        seen.append(json.loads(request.content)["question"])
        await asyncio.sleep(0.01)
        in_flight -= 1
        return httpx.Response(200, json=BODY)

    results, seconds = run(handler, 20, 4)
    assert most == 4 and sorted(seen) == sorted(f"q{i}" for i in range(20))
    level = summarize(4, results, seconds)
    assert (level["requests"], level["errors"], level["differs"]) == (20, 0, [])
    assert level["p50_ms"] is not None and level["requests_per_second"] > 0


def test_a_different_answer_or_a_failure_under_load_is_reported() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        question = json.loads(request.content)["question"]
        if question == "q1":
            return httpx.Response(200, json={**BODY, "answer": "Something else entirely."})
        if question == "q2":
            return httpx.Response(503, json={"detail": "replay mode"})
        if question == "q3":
            raise httpx.ReadTimeout("slow")
        return httpx.Response(200, json=BODY)

    results, seconds = run(handler, 5, 2)
    level = summarize(2, results, seconds)
    differs = {r["id"]: r["differs"] for r in level["differs"]}
    assert differs == {"q1": ["answer"], "q2": ["status 503"], "q3": ["error ReadTimeout"]}
    assert level["errors"] == 2


def test_server_usage_counts_cpu_and_a_replaced_worker() -> None:
    from filing_analyst.evals.load_test import server_usage

    before = {1: 1.0, 2: 10.0, 3: 20.0}
    after = {1: 1.5, 2: 14.0, 4: 3.0}  # worker 3 was killed and replaced by 4
    usage = server_usage(before, after, set())
    assert usage["cpu_seconds"] == 7.5 and usage["processes_replaced"] == 1


def test_this_process_is_found_with_its_cpu_time() -> None:
    import os

    from filing_analyst.evals.load_test import cpu_seconds, process_tree

    me = os.getpid()
    assert me in process_tree(me) and cpu_seconds({me})[me] > 0
