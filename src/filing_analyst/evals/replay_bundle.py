"""The replay bundle (D-042): what a replay of the analyst test answers reads, packed so
the demo runs on any machine, without the author's `data/` or cloud credentials.

    python -m filing_analyst.evals.replay_bundle fetch     # anyone: download into data/
    python -m filing_analyst.evals.replay_bundle build     # the author: pack it from data/
    python -m filing_analyst.evals.replay_bundle verify --label fetched   # check data/

`build` runs the D-039 replay of `analyst_test/final` in-process and records what it
reads: every file it opens under the data directory, the directories it lists, and the
response-cache entries it hits. It packs those files, the facts store (which DuckDB opens
outside Python) and a new cache file holding only those entries into
dist/replay-bundle.tar.gz, with a manifest of each file's size and SHA-256. It writes the
archive's URL, size and SHA-256 to evals/replay_bundle.json, which is committed; the
archive itself is uploaded to the GitHub release named there.

`fetch` downloads the archive named there, checks its SHA-256 before reading it, and
extracts it into the data directory. It refuses a member whose path would land outside
that directory, and never overwrites a file that is already there.

`verify` checks each file the manifest lists against its SHA-256 and writes what matched,
differed, is missing, or is there unlisted to evals/results/api/bundle_verify_<label>.json.

To check a bundle, extract it into an empty directory and replay from it:

    FILING_ANALYST_DATA_DIR=/tmp/b FILING_ANALYST_CACHE_PATH=/tmp/b/cache/llm_responses.sqlite \\
        python -m filing_analyst.evals.api_replay analyst_test final --label bundle
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from filing_analyst.evals.provenance import git_state

POINTER = Path("evals/replay_bundle.json")  # the published archive: URL, size, SHA-256
DIST = Path("dist")
ARCHIVE = "replay-bundle.tar.gz"
MANIFEST = "replay_manifest.json"
CACHE_MEMBER = "cache/llm_responses.sqlite"  # where the settings' default cache path is
CONFIG, RUN = "analyst_test", "final"
TAG = "replay-bundle-1"  # the GitHub release that holds the archive
URL = f"https://github.com/deepakj111/filing-analyst/releases/download/{TAG}/{ARCHIVE}"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def select(
    data_dir: Path, opened: Iterable[str], listed: Iterable[str], cache_path: Path
) -> list[Path]:
    """The files a bundle holds, relative to `data_dir`: those opened under it and those
    in the directories listed under it, plus the facts store. The response cache is left
    out: the bundle carries a copy holding only the entries the replay hit."""
    root = data_dir.resolve()
    cache = {cache_path.resolve()} | {
        cache_path.resolve().with_name(cache_path.name + s) for s in ("-wal", "-shm")
    }
    chosen: set[Path] = set()
    for name in opened:
        p = Path(name).resolve()
        if p.is_file() and p.is_relative_to(root) and p not in cache:
            chosen.add(p)
    for name in listed:
        d = Path(name).resolve()
        if d.is_dir() and d.is_relative_to(root):
            chosen |= {p for p in d.iterdir() if p.is_file()}
    facts_store = root / "facts.duckdb"
    if facts_store.exists():
        chosen.add(facts_store)
    return sorted(p.relative_to(root) for p in chosen)


def copy_entries(source: Path, target: Path, keys: Iterable[str]) -> int:
    """A new response cache at `target` holding only the entries of `source` under
    `keys`, in the schema `cache.ResponseCache` reads."""
    target.parent.mkdir(parents=True, exist_ok=True)
    src = sqlite3.connect(f"file:{source}?mode=ro", uri=True)
    dst = sqlite3.connect(target)
    dst.execute(
        "CREATE TABLE IF NOT EXISTS responses (key TEXT PRIMARY KEY, namespace TEXT NOT NULL,"
        " value TEXT NOT NULL)"
    )
    n = 0
    for key in sorted(set(keys)):
        row = src.execute(
            "SELECT key, namespace, value FROM responses WHERE key = ?", (key,)
        ).fetchone()
        if row is not None:
            dst.execute("INSERT OR REPLACE INTO responses VALUES (?, ?, ?)", row)
            n += 1
    dst.commit()
    dst.close()
    src.close()
    return n


def trace() -> dict[str, Any]:
    """Replay `analyst_test/final` in-process and record what it reads. Run in its own
    process (see `build`): the audit hook cannot be removed once added."""
    os.environ["FILING_ANALYST_API_OFFLINE"] = "true"
    from filing_analyst.evals.api_replay import RESULTS, namespace_of, replay

    os.environ["FILING_ANALYST_API_NAMESPACE"] = namespace_of(CONFIG, RUN)
    opened: set[str] = set()
    listed: set[str] = set()

    def hook(event: str, args: tuple[Any, ...]) -> None:
        if event == "open" and args and isinstance(args[0], str | bytes | os.PathLike):
            opened.add(os.path.realpath(os.fsdecode(args[0])))
        elif (
            event in ("os.listdir", "os.scandir")
            and args
            and isinstance(args[0], str | bytes | os.PathLike)
        ):
            listed.add(os.path.realpath(os.fsdecode(args[0])))

    sys.addaudithook(hook)

    from filing_analyst import cache

    hits: set[str] = set()
    get = cache.ResponseCache.get

    def recording_get(self: cache.ResponseCache, key: str) -> dict[str, Any] | None:
        value = get(self, key)
        if value is not None:
            hits.add(key)
        return value

    cache.ResponseCache.get = recording_get  # type: ignore[method-assign]

    from fastapi.testclient import TestClient

    from filing_analyst import api

    lines = (RESULTS / CONFIG / RUN / "answers.jsonl").read_text().splitlines()
    rows = [r for r in map(json.loads, lines) if r.get("label") != "error"]
    with TestClient(api.app) as client:  # startup lists the corpus
        for path in ("/health", "/examples", "/companies", "/metrics"):
            client.get(path)
        results = replay(client, rows, api.UNREPLAYABLE)
    bad = [r["id"] for r in results if r["differs"]]
    if bad:
        raise SystemExit(f"the replay differs on {len(bad)} questions; not packing: {bad[:5]}")
    return {"opened": sorted(opened), "listed": sorted(listed), "keys": sorted(hits),
            "questions": len(results)}  # fmt: skip


def build(out_dir: Path) -> dict[str, Any]:
    from filing_analyst.config import get_settings

    s = get_settings()
    out_dir.mkdir(parents=True, exist_ok=True)
    traced = out_dir / "trace.json"
    # The trace runs in a child process, so its audit hook and patched cache stay there.
    subprocess.run(  # noqa: S603 (fixed arguments)
        [sys.executable, "-m", "filing_analyst.evals.replay_bundle", "_trace", str(traced)],
        check=True,
    )
    seen = json.loads(traced.read_text())
    files = select(s.data_dir, seen["opened"], seen["listed"], s.cache_path)
    archive = out_dir / ARCHIVE
    with tempfile.TemporaryDirectory() as tmp:
        cache_copy = Path(tmp) / "llm_responses.sqlite"
        entries = copy_entries(s.cache_path, cache_copy, seen["keys"])
        if entries != len(seen["keys"]):
            raise SystemExit(f"copied {entries} cache entries of {len(seen['keys'])}")
        listing = [(str(f), s.data_dir / f) for f in files] + [(CACHE_MEMBER, cache_copy)]
        manifest = {
            "built_at_commit": git_state()["commit"],
            "replays": f"{CONFIG}/{RUN}",
            "cache_entries": entries,
            "files": {
                name: {"bytes": p.stat().st_size, "sha256": sha256(p)} for name, p in listing
            },
        }
        manifest_path = Path(tmp) / MANIFEST
        manifest_path.write_text(json.dumps(manifest, indent=1) + "\n")
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(manifest_path, arcname=MANIFEST)
            for name, p in listing:
                tar.add(p, arcname=name)
    summary = {
        "archive": ARCHIVE,
        "bytes": archive.stat().st_size,
        "sha256": sha256(archive),
        "built_at_commit": manifest["built_at_commit"],
        "files": len(listing),
        "unpacked_bytes": sum(f["bytes"] for f in manifest["files"].values()),
        "cache_entries": entries,
    }
    POINTER.write_text(json.dumps({"url": URL, **summary}, indent=2) + "\n")
    return summary


def safe_members(tar: tarfile.TarFile, into: Path) -> list[tarfile.TarInfo]:
    """The archive's regular files, each checked to land inside `into`."""
    root = into.resolve()
    members = []
    for m in tar.getmembers():
        target = (root / m.name).resolve()
        if not m.isfile() or Path(m.name).is_absolute() or not target.is_relative_to(root):
            raise SystemExit(f"refusing archive member {m.name!r}: not a file inside {root}")
        members.append(m)
    return members


def extract(archive: Path, expected_sha256: str, into: Path) -> list[str]:
    """Check the archive's SHA-256, then extract its files into `into`, never over an
    existing one. Returns the names extracted."""
    got = sha256(archive)
    if got != expected_sha256:
        raise SystemExit(f"{archive}: SHA-256 {got} is not the published {expected_sha256}")
    with tarfile.open(archive, "r:gz") as tar:
        members = safe_members(tar, into)
        present = [m.name for m in members if (into / m.name).exists()]
        if present:
            raise SystemExit(
                f"{len(present)} files are already in {into}, e.g. {present[0]}; "
                "extract into an empty data directory (FILING_ANALYST_DATA_DIR)"
            )
        tar.extractall(into, members=members, filter="data")
    return [m.name for m in members]


def fetch(into: Path) -> None:
    import httpx

    pointer = json.loads(POINTER.read_text())
    if (into / MANIFEST).exists():  # checked before downloading 181 MB to refuse it
        raise SystemExit(f"a bundle is already in {into} ({MANIFEST}); nothing to fetch")
    into.mkdir(parents=True, exist_ok=True)
    part = into / (ARCHIVE + ".part")
    print(f"downloading {pointer['bytes'] / 1e6:.0f} MB from {pointer['url']}")
    try:
        with httpx.stream("GET", pointer["url"], follow_redirects=True, timeout=60.0) as r:
            r.raise_for_status()
            with part.open("wb") as f:
                for chunk in r.iter_bytes(1 << 20):
                    f.write(chunk)
        names = extract(part, pointer["sha256"], into)
    finally:  # a refused or broken download leaves nothing in the data directory
        part.unlink(missing_ok=True)
    print(f"extracted {len(names)} files into {into}")


def verify(into: Path) -> dict[str, Any]:
    """Each file the bundle's manifest lists, checked against its SHA-256 in `into`; and
    the files there that the manifest does not list (the manifest itself excluded)."""
    manifest = json.loads((into / MANIFEST).read_text())
    listed: dict[str, dict[str, Any]] = manifest["files"]
    differ, missing = [], []
    for name, info in sorted(listed.items()):
        path = into / name
        if not path.is_file():
            missing.append(name)
        elif sha256(path) != info["sha256"]:
            differ.append(name)
    present = {p.relative_to(into).as_posix() for p in into.rglob("*") if p.is_file()}
    unlisted = sorted(present - set(listed) - {MANIFEST})
    return {
        "built_at_commit": manifest["built_at_commit"],
        "listed": len(listed),
        "matched": len(listed) - len(differ) - len(missing),
        "differ": differ,
        "missing": missing,
        "unlisted": unlisted,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else "")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("fetch", help="download the published bundle into the data directory")
    v = sub.add_parser("verify", help="check the data directory's files against the manifest")
    v.add_argument("--label", required=True, help="names evals/results/api/bundle_verify_<label>")
    b = sub.add_parser("build", help="pack the bundle from the data directory")
    b.add_argument("--out", type=Path, default=DIST)
    t = sub.add_parser("_trace")  # internal: the child process `build` starts
    t.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.command == "_trace":
        args.out.write_text(json.dumps(trace()))
    elif args.command == "build":
        print(json.dumps(build(args.out), indent=2))
    elif args.command == "verify":
        from filing_analyst.config import get_settings

        report = {"label": args.label, **verify(get_settings().data_dir)}
        out = Path("evals/results/api") / f"bundle_verify_{args.label}.json"
        out.write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2))
    else:
        from filing_analyst.config import get_settings

        fetch(get_settings().data_dir)


if __name__ == "__main__":
    main()
