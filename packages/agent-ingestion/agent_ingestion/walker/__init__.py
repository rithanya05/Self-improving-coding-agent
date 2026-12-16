"""agent_ingestion.walker — walk a repo, collect what to scan.

Module 1 (trigger/ingestion), file-collection half: every .py file
under the repo except venvs, caches and build output. The graph's
ingest node uses this; agent_rag's chunker shares the same skip set.
"""

from __future__ import annotations

from pathlib import Path

__all__ = ["SKIP_DIRS", "collect_py_files", "read_file", "repo_summary"]

SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".agent_chroma",
    "node_modules",
    ".tox",
    "dist",
    "build",
    ".eggs",
}


def collect_py_files(repo_path: str | Path) -> list[Path]:
    """All .py files under repo_path, skipping venv/.git/etc."""
    root = Path(repo_path)
    return [
        p
        for p in sorted(root.rglob("*.py"))
        if not any(part in SKIP_DIRS for part in p.parts)
    ]


def read_file(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8", errors="replace")


def repo_summary(repo_path: str | Path) -> dict:
    """File/line counts for the scan header and health score."""
    files = collect_py_files(repo_path)
    total_lines = 0
    for f in files:
        try:
            total_lines += len(read_file(f).splitlines())
        except OSError:
            pass
    return {
        "repo": str(repo_path),
        "py_files": len(files),
        "total_lines": total_lines,
        "files": [str(f) for f in files],
    }
