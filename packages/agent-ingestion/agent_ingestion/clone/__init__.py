"""agent_ingestion.clone — fetch the repo to scan.

Production ingestion: a webhook names a repo and ref; the worker
shallow-clones it into a temp workspace, scans, and deletes it.
Shallow (--depth 1) because detection needs the tree, not history —
git_history attribution is a local/full-clone feature.

Private repos authenticate with GITHUB_TOKEN, injected into the
clone URL for the clone command only and never logged or returned.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

__all__ = ["clone_repo", "workspace"]


def clone_repo(repo: str, ref: str = "main",
               dest: str | Path | None = None,
               token: str | None = None, timeout: int = 120) -> Path:
    """Shallow-clone owner/name (or a full URL) at ref; returns the path.

    Raises RuntimeError with git's stderr on failure — a failed clone
    is a failed scan, reported, never silently scanned-empty.
    """
    if repo.startswith(("https://", "git@", "/", ".")) or Path(repo).exists():
        url = repo
    else:
        token = token or os.environ.get("GITHUB_TOKEN", "")
        auth = f"x-access-token:{token}@" if token else ""
        url = f"https://{auth}github.com/{repo}.git"
    dest = Path(dest) if dest else Path(
        tempfile.mkdtemp(prefix="agent_clone_"))
    result = subprocess.run(
        ["git", "clone", "--depth", "1", "--branch", ref, url, str(dest)],
        capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0:
        # strip any token from the error before it reaches logs
        detail = result.stderr.replace(token, "***") if token else result.stderr
        raise RuntimeError(f"clone of {repo}@{ref} failed: {detail.strip()}")
    return dest


class workspace:
    """Context manager: clone, yield path, always clean up.

    with workspace("owner/name", ref="main") as repo_path:
        run_scan(str(repo_path), apply_fixes=True)
    """

    def __init__(self, repo: str, ref: str = "main",
                 token: str | None = None):
        self.repo, self.ref, self.token = repo, ref, token
        self.path: Path | None = None

    def __enter__(self) -> Path:
        self.path = clone_repo(self.repo, self.ref, token=self.token)
        return self.path

    def __exit__(self, *exc) -> None:
        if self.path is not None:
            shutil.rmtree(self.path, ignore_errors=True)
