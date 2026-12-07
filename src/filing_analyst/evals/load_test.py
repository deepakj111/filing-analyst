"""Load test of the replay service (D-040).

    python -m filing_analyst.evals.load_test --url http://localhost:8000 --label one_process

Sends every question `GET /examples` lists (in replay mode, the 188 the cache can serve)
to its endpoint, in a fixed shuffled order, from a closed loop of c clients: each client
sends its next request when its last one returns. Each concurrency level sends all of
them once, after one warm-up pass that isn't recorded.

Every response is checked against the analyst test `final` run's record by the D-039
comparison (answer text, cited pages, cited facts). The test fails on any non-200 or any
difference: under load, a difference is a concurrency bug.

Writes evals/results/api/load_<label>.json: p50/p95/p99/max latency, requests per second
and errors per level, the load generator's CPU time, and the machine. With --pid, also the
server's CPU time, resident memory and how many of its processes were replaced during the
run (a uvicorn worker killed and restarted), counting the process and its children. Needs a
running server in replay mode and no API access.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import platform
import random
import time
from pathlib import Path
from typing import Any

import httpx

from filing_analyst.evals.api_replay import RESULTS, compare, namespace_of

OUT_DIR = Path("evals/results/api")
LEVELS = (1, 2, 4, 8, 16, 32)
CONFIG, RUN = "analyst_test", "final"


def percentile(ms: list[float], q: float) -> float | None:
    """Nearest-rank percentile of `ms` (q in 0..100): a latency some request really had."""
    if not ms:
        return None
    ordered = sorted(ms)
    return ordered[max(0, math.ceil(q / 100 * len(ordered)) - 1)]


async def run_level(
    client: httpx.AsyncClient,
    examples: list[dict[str, Any]],
    rows: dict[str, dict[str, Any]],
    concurrency: int,
) -> tuple[list[dict[str, Any]], float]:
    """Send each example once from `concurrency` clients; the results and the wall time."""
    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
    for e in examples:
        queue.put_nowait(e)
    results: list[dict[str, Any]] = []

    async def worker() -> None:
        while True:
            try:
                e = queue.get_nowait()
            except asyncio.QueueEmpty:
                return
            started, kind = time.perf_counter(), ""
            try:
                r = await client.post(e["endpoint"], json=e["request"])
                status, body = r.status_code, (r.json() if r.status_code == 200 else None)
            except httpx.HTTPError as exc:
                status, body = 0, None
                kind = type(exc).__name__
            ms = (time.perf_counter() - started) * 1000
            if status == 200 and body is not None:
                differs = compare(rows[e["id"]], body)
            else:
                differs = [f"status {status}" if status else f"error {kind}"]
            results.append({"id": e["id"], "status": status, "ms": round(ms, 1),
                            "differs": differs})  # fmt: skip

    started = time.perf_counter()
    await asyncio.gather(*(worker() for _ in range(concurrency)))
    return results, time.perf_counter() - started


def summarize(concurrency: int, results: list[dict[str, Any]], seconds: float) -> dict[str, Any]:
    ms = [r["ms"] for r in results if r["status"] == 200]
    return {
        "concurrency": concurrency,
        "requests": len(results),
        "seconds": round(seconds, 2),
        "requests_per_second": round(len(results) / seconds, 2) if seconds else None,
        "p50_ms": percentile(ms, 50),
        "p95_ms": percentile(ms, 95),
        "p99_ms": percentile(ms, 99),
        "max_ms": max(ms) if ms else None,
        "errors": sum(r["status"] != 200 for r in results),
        "differs": [r for r in results if r["differs"]],
    }


def process_tree(pid: int) -> set[int]:
    """`pid` and its descendants, such as uvicorn's workers, from /proc."""
    parents: dict[int, int] = {}
    for entry in Path("/proc").iterdir():
        if entry.name.isdigit():
            try:
                stat = (entry / "stat").read_text()
            except OSError:
                continue
            parents[int(entry.name)] = int(stat.rsplit(")", 1)[1].split()[1])
    tree, frontier = {pid}, [pid]
    while frontier:
        children = [p for p, parent in parents.items() if parent in frontier and p not in tree]
        tree.update(children)
        frontier = children
    return tree


def resident_mb(pids: set[int]) -> float:
    """Resident memory of these processes, in MB."""
    kb = 0
    for p in pids:
        try:
            status = Path(f"/proc/{p}/status").read_text()
        except OSError:
            continue
        kb += next((int(x.split()[1]) for x in status.splitlines() if x.startswith("VmRSS")), 0)
    return round(kb / 1024, 1)


def cpu_seconds(pids: set[int]) -> dict[int, float]:
    """User plus system CPU time each live process has used so far."""
    tick = os.sysconf("SC_CLK_TCK")
    out = {}
    for p in pids:
        try:
            fields = Path(f"/proc/{p}/stat").read_text().rsplit(")", 1)[1].split()
        except OSError:
            continue
        out[p] = (int(fields[11]) + int(fields[12])) / tick
    return out


def server_usage(
    before: dict[int, float], after: dict[int, float], tree_after: set[int]
) -> dict[str, Any]:
    """What the server used between two samples. A process replaced in between (a worker
    killed and restarted) loses the CPU time it used, so the total is then a lower bound."""
    replaced = sorted(set(before) - set(after))
    used = sum(after[p] - before.get(p, 0.0) for p in after)
    return {"cpu_seconds": round(used, 1), "processes_replaced": len(replaced),
            "processes": len(tree_after), "resident_mb": resident_mb(tree_after)}  # fmt: skip


def machine() -> dict[str, Any]:
    cpu = next(
        (line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
         if line.startswith("model name")), platform.processor(),
    )  # fmt: skip
    mem_kb = int(Path("/proc/meminfo").read_text().split()[1])
    return {"cpu": cpu, "logical_cores": os.cpu_count(), "memory_gb": round(mem_kb / 2**20, 1),
            "system": platform.platform(), "python": platform.python_version()}  # fmt: skip


async def main_async(args: argparse.Namespace) -> dict[str, Any]:
    lines = (RESULTS / CONFIG / RUN / "answers.jsonl").read_text().splitlines()
    rows = {r["id"]: r for r in map(json.loads, lines)}
    most = max(args.levels)
    limits = httpx.Limits(max_connections=most, max_keepalive_connections=most)
    async with httpx.AsyncClient(base_url=args.url, timeout=300.0, limits=limits) as client:
        health = (await client.get("/health")).json()
        if not health["replay"]:
            raise SystemExit("the server is not in replay mode; it would call the model")
        if health["namespace"] != namespace_of(CONFIG, RUN):
            raise SystemExit(f"the server replays {health['namespace']}, not the final run")
        examples = (await client.get("/examples")).json()
        random.Random(0).shuffle(examples)  # noqa: S311 (a fixed order, not a secret)

        tree = process_tree(args.pid) if args.pid else set()
        server_before = cpu_seconds(tree)
        client_before = time.process_time()
        warm, warm_s = await run_level(client, examples, rows, args.levels[0])
        levels = []
        for c in args.levels:
            results, seconds = await run_level(client, examples, rows, c)
            level = summarize(c, results, seconds)
            levels.append(level)
            print(json.dumps({k: v for k, v in level.items() if k != "differs"}))
    client_cpu = time.process_time() - client_before
    server = None
    if args.pid:
        tree_after = process_tree(args.pid)
        server = server_usage(server_before, cpu_seconds(tree_after), tree_after)
    sent = len(warm) + sum(level["requests"] for level in levels)
    return {
        "label": args.label,
        "target": args.url,
        "server_command": args.server,
        "namespace": health["namespace"],
        "questions": len(examples),
        "order": "shuffled, seed 0",
        "warm_up": {
            "concurrency": args.levels[0],
            "seconds": round(warm_s, 2),
            "errors": sum(r["status"] != 200 for r in warm),
        },
        "levels": levels,
        "requests_sent": sent,
        "server": server,
        "server_cpu_ms_per_request": round(server["cpu_seconds"] * 1000 / sent, 1)
        if server
        else None,
        "client_cpu_seconds": round(client_cpu, 1),
        "machine": machine(),
        "passed": all(not level["differs"] for level in levels),
        "note": "timings and memory depend on the machine and on the load generator "
        "running beside the server; the match counts don't",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--label", required=True, help="names the output file")
    parser.add_argument("--server", default="", help="how the server was started, recorded")
    parser.add_argument(
        "--pid", type=int, help="the server's process id: its CPU time, memory and restarts"
    )
    parser.add_argument(
        "--levels",
        type=lambda s: tuple(int(x) for x in s.split(",")),
        default=LEVELS,
        help="comma-separated concurrency levels",
    )
    args = parser.parse_args()
    report = asyncio.run(main_async(args))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"load_{args.label}.json"
    out.write_text(json.dumps(report, indent=2) + "\n")
    if not report["passed"]:
        raise SystemExit(f"responses differ or failed under load; see {out}")


if __name__ == "__main__":
    main()
