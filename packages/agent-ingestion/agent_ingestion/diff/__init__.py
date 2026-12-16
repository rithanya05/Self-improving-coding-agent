"""agent_ingestion.diff — what changed between two refs.

Scopes a webhook-triggered scan to what the push actually touched
instead of rescanning the whole repo. Degrades to [] off-git.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

__all__ = ["changed_files", "changed_py_files"]


def changed_files(repo_path: str | Path, base: str,
                  head: str = "HEAD") -> list[str]:
    """Files changed between two refs (base...head)."""
    try:
        out = subprocess.run(
            ["git", "-C", str(repo_path), "diff", "--name-only",
             f"{base}...{head}"],
            capture_output=True, text=True, timeout=15)
        if out.returncode != 0:
            return []
        return [line for line in out.stdout.strip().splitlines()
                if line.strip()]
    except Exception:
        return []


def changed_py_files(repo_path: str | Path, base: str,
                     head: str = "HEAD") -> list[str]:
    """Changed .py files only — the incremental scan scope."""
    return [f for f in changed_files(repo_path, base, head)
            if f.endswith(".py")]
