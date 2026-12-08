"""Check that the API is the evaluated system: replay an agent eval run through it (D-039).

    python -m filing_analyst.evals.api_replay analyst_test final

Starts the API in-process in replay mode, reading the agent's turns from the run's cache
namespace (`answers:<config>:<run>:r0`, or the run it is a `replay_of`). It sends every
question of the run to POST /ask and compares the answer text, the cited pages and the
cited facts with the run's answers.jsonl. A cached turn is served only for a
byte-identical request, so a match means the API ran the same agent, with the same tools
and prompts, as the eval.

Pass condition (D-039): every question the cache can serve is identical, and each
question in `api.UNREPLAYABLE` gets the replay-miss status (503), never a different
answer. Writes evals/results/api/replay_<config>_<run>.json and fails otherwise.

With --url it checks a running server instead, such as the compose stack, and writes
replay_<config>_<run>_http.json. Needs no API access.
"""

from __future__ import annotations

import argparse
import json
import os
import time
import tomllib
from pathlib import Path
from typing import Any

RESULTS = Path("evals/results/answers")
CONFIGS = Path("evals/configs")
OUT_DIR = Path("evals/results/api")


def expected(row: dict[str, Any]) -> dict[str, Any]:
    """What the API must return for an eval row: the same answer (or the no-answer status
    for one under the minimum length) and the same sources, each listed once."""
    from filing_analyst.api import NO_ANSWER, status_of

    status = status_of(row["answer"], bool(row["answerable_flag"]))
    return {
        "status": status,
        "answer": NO_ANSWER if status == "no_answer" else row["answer"],
        "pages": list(dict.fromkeys((d, p + 1) for d, p in row["cited_pages"])),
        "facts": list(dict.fromkeys((f, t) for f, t in row.get("cited_facts", []))),
    }


def compare(row: dict[str, Any], body: dict[str, Any]) -> list[str]:
    """Fields where the API's response differs from the eval's record."""
    want = expected(row)
    got = {
        "status": body["status"],
        "answer": body["answer"],
        "pages": [(c["filing"], c["page"]) for c in body["citations"]],
        "facts": [(f["filing"], f["fact"]) for f in body["facts"]],
    }
    return [k for k in want if want[k] != got[k]]


def replay(
    client: Any, rows: list[dict[str, Any]], unreplayable: frozenset[str]
) -> list[dict[str, Any]]:
    """Send each question to /ask on `client` (TestClient or httpx.Client) and compare."""
    results = []
    for row in rows:
        started = time.perf_counter()
        r = client.post("/ask", json={"question": row["question"]})
        ms = round((time.perf_counter() - started) * 1000, 1)
        if row["id"] in unreplayable:
            differs = [] if r.status_code == 503 else ["expected 503"]
            results.append({"id": row["id"], "status": r.status_code, "ms": ms,
                            "differs": differs, "unreplayable": True})  # fmt: skip
        elif r.status_code != 200:
            results.append({"id": row["id"], "status": r.status_code, "ms": ms,
                            "differs": ["status"]})  # fmt: skip
        else:
            results.append({"id": row["id"], "status": 200, "ms": ms,
                            "differs": compare(row, r.json())})  # fmt: skip
    return results


def namespace_of(config: str, run: str) -> str:
    spec = tomllib.loads((CONFIGS / f"{config}.toml").read_text())
    match = [r for r in spec["run"] if r["name"] == run]
    if not match:
        raise SystemExit(f"no run named {run!r} in {config}")
    return f"answers:{config}:{match[0].get('replay_of', run)}:r0"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("config")
    parser.add_argument("run")
    parser.add_argument(
        "--url",
        help="check a running server (e.g. the compose stack at http://localhost:8000) "
        "instead of starting the app in-process; it must be in replay mode",
    )
    parser.add_argument(
        "--label", help="added to the result file's name, e.g. for a check of the replay bundle"
    )
    args = parser.parse_args()
    namespace = namespace_of(args.config, args.run)
    lines = (RESULTS / args.config / args.run / "answers.jsonl").read_text().splitlines()
    rows = [r for r in map(json.loads, lines) if r.get("label") != "error"]

    from filing_analyst.api import UNREPLAYABLE

    started = time.time()
    startup_s: float | None = None
    if args.url:
        import httpx

        with httpx.Client(base_url=args.url, timeout=300.0) as client:
            health = client.get("/health").json()
            if not health["replay"]:
                raise SystemExit("the server is not in replay mode; it would call the model")
            if health["namespace"] != namespace:
                raise SystemExit(f"the server replays {health['namespace']}, not {namespace}")
            results = replay(client, rows, UNREPLAYABLE)
    else:
        os.environ["FILING_ANALYST_API_OFFLINE"] = "true"
        os.environ["FILING_ANALYST_API_NAMESPACE"] = namespace

        from fastapi.testclient import TestClient

        from filing_analyst import api
        from filing_analyst.config import get_settings

        get_settings.cache_clear()
        api.get_service.cache_clear()
        with TestClient(api.app) as client:  # runs startup, which loads the corpus
            startup_s = round(time.time() - started, 1)
            results = replay(client, rows, UNREPLAYABLE)

    served = sorted(r["ms"] for r in results if r["status"] == 200)
    differs = [r for r in results if r["differs"]]
    report: dict[str, Any] = {
        "run": f"{args.config}/{args.run}",
        "target": args.url or "in-process",
        "namespace": namespace,
        "questions": len(rows),
        "identical": sum(r["status"] == 200 and not r["differs"] for r in results),
        "unreplayable_as_expected": sum(
            bool(r.get("unreplayable")) and not r["differs"] for r in results
        ),
        "differs": differs,
        "startup_seconds": startup_s,
        "response_ms_median": served[len(served) // 2] if served else None,
        "note": "timings depend on the machine; the match counts don't",
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    suffix = ("_http" if args.url else "") + (f"_{args.label}" if args.label else "")
    out = OUT_DIR / f"replay_{args.config}_{args.run}{suffix}.json"
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "differs"}, indent=2))
    if differs:
        raise SystemExit(f"{len(differs)} questions differ; see {out}")


if __name__ == "__main__":
    main()
