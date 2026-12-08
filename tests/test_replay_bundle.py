"""The replay bundle (D-042): what it packs, and how it is unpacked. No network."""

from __future__ import annotations

import io
import json
import tarfile
from pathlib import Path

import pytest

from filing_analyst.cache import ResponseCache
from filing_analyst.evals import replay_bundle as rb


def touch(path: Path, text: str = "x") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def test_it_packs_what_was_opened_or_listed_under_data_and_the_facts_store(
    tmp_path: Path,
) -> None:
    data = tmp_path / "data"
    opened = touch(data / "indexes" / "a.npy")
    touch(data / "indexes" / "unused.npy")
    touch(data / "analyst" / "filings" / "A_10K.htm")
    touch(data / "analyst" / "filings" / "B_10K.htm")
    touch(data / "facts.duckdb")
    cache = touch(data / "cache" / "llm_responses.sqlite")
    touch(data / "cache" / "llm_responses.sqlite-wal")
    outside = touch(tmp_path / "elsewhere.txt")

    files = rb.select(
        data,
        opened=[str(opened), str(cache), str(cache) + "-wal", str(outside), str(data / "gone")],
        listed=[str(data / "analyst" / "filings"), str(tmp_path)],
        cache_path=cache,
    )
    assert [str(f) for f in files] == [
        "analyst/filings/A_10K.htm",
        "analyst/filings/B_10K.htm",
        "facts.duckdb",
        "indexes/a.npy",
    ]


def test_the_cache_copy_holds_only_the_entries_hit(tmp_path: Path) -> None:
    source = ResponseCache(tmp_path / "all.sqlite")
    for key in ("k1", "k2", "k3"):
        source.put(key, "ns", {"value": key})
    source.close()

    target = tmp_path / "bundle" / "cache.sqlite"
    assert rb.copy_entries(tmp_path / "all.sqlite", target, ["k1", "k3", "k3", "missing"]) == 2
    copy = ResponseCache(target)
    assert copy.get("k1") == {"value": "k1"} and copy.get("k3") == {"value": "k3"}
    assert copy.get("k2") is None


def archive(tmp_path: Path, members: dict[str, bytes]) -> tuple[Path, str]:
    path = tmp_path / "bundle.tar.gz"
    with tarfile.open(path, "w:gz") as tar:
        for name, body in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(body)
            tar.addfile(info, io.BytesIO(body))
    return path, rb.sha256(path)


def test_it_extracts_only_an_archive_with_the_published_checksum(tmp_path: Path) -> None:
    path, digest = archive(tmp_path, {"facts.duckdb": b"db", "cache/c.sqlite": b"c"})
    into = tmp_path / "data"
    with pytest.raises(SystemExit, match="SHA-256"):
        rb.extract(path, "0" * 64, into)
    assert not into.exists()
    assert sorted(rb.extract(path, digest, into)) == ["cache/c.sqlite", "facts.duckdb"]
    assert (into / "cache" / "c.sqlite").read_bytes() == b"c"


@pytest.mark.parametrize("name", ["../escape.txt", "/etc/escape.txt", "a/../../escape.txt"])
def test_it_refuses_a_member_that_would_land_outside_data(tmp_path: Path, name: str) -> None:
    path, digest = archive(tmp_path, {"ok.txt": b"ok", name: b"bad"})
    with pytest.raises(SystemExit, match="refusing"):
        rb.extract(path, digest, tmp_path / "data")
    assert not (tmp_path / "escape.txt").exists() and not (tmp_path / "data" / "ok.txt").exists()


def test_it_never_overwrites_a_file_already_in_data(tmp_path: Path) -> None:
    path, digest = archive(tmp_path, {"facts.duckdb": b"new"})
    existing = touch(tmp_path / "data" / "facts.duckdb", "mine")
    with pytest.raises(SystemExit, match="already in"):
        rb.extract(path, digest, tmp_path / "data")
    assert existing.read_text() == "mine"


def test_the_committed_pointer_names_the_release_archive() -> None:
    pointer = json.loads(rb.POINTER.read_text())
    assert pointer["url"] == rb.URL and pointer["url"].endswith("/" + rb.ARCHIVE)
    assert len(pointer["sha256"]) == 64 and pointer["bytes"] < 2_000_000_000
