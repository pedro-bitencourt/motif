"""Development operations shared by Motif's consumers."""

import os
import subprocess
from pathlib import Path


def checkout_status(checkout: str | Path) -> tuple[str, bool]:
    """Return the full Git revision and whether the checkout is clean.

    Untracked files count as changes. Git failures propagate to the caller.
    """
    environment = dict(os.environ, GIT_OPTIONAL_LOCKS="0")

    def git(*arguments: str) -> str:
        completed = subprocess.run(
            ["git", "-c", "core.fsmonitor=false", *arguments],
            cwd=checkout, env=environment, check=True, capture_output=True, text=True,
        )
        return completed.stdout.strip()

    revision = git("rev-parse", "HEAD")
    clean = not git("status", "--porcelain=v1", "--untracked-files=normal")
    return revision, clean
