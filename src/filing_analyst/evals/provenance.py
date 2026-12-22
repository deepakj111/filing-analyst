"""The commit a run came from, and any files changed since, recorded with its results."""

from __future__ import annotations

import shutil
import subprocess
from typing import Any


def git_state() -> dict[str, Any]:
    git = shutil.which("git") or "git"

    def run(*args: str) -> str:
        return subprocess.run(  # noqa: S603 (fixed arguments)
            [git, *args], capture_output=True, text=True, check=True
        ).stdout.strip()

    # Paths with uncommitted changes; the runner's own result files don't count.
    status = run("status", "--porcelain", "--", ".", ":(exclude)evals/results")
    return {"commit": run("rev-parse", "HEAD"), "uncommitted": porcelain_paths(status)}


def porcelain_paths(status: str) -> list[str]:
    """Paths from `git status --porcelain` output ("XY path" per line).

    Split rather than slice: the status column can start with a space that
    surrounding code may already have stripped.
    """
    return sorted(line.split(maxsplit=1)[1] for line in status.splitlines() if line.strip())
