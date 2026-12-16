"""agent_graph/nodes/ingest.py — the ingest node.

First node in the graph: walk the repo, collect its Python files, and
record a small summary (file count, total lines) in the state. Every
later node works from `state["files"]` instead of re-walking the tree.

The collection logic lives here for now; if an agent-ingestion package
is built later, `collect_py_files` and `repo_summary` move there and
this node becomes a thin wrapper.
"""

from __future__ import annotations

from pathlib import Path

from ..state import GraphState

__all__ = ["ingest", "collect_py_files", "repo_summary", "SKIP_DIRS"]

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


def repo_summary(repo_path: str | Path) -> dict:
    """File list plus counts, for the state and the health score."""
    files = collect_py_files(repo_path)
    total_lines = 0
    for f in files:
        try:
            total_lines += len(
                f.read_text(encoding="utf-8", errors="replace").splitlines()
            )
        except OSError:
            pass
    return {
        "repo": str(repo_path),
        "py_files": len(files),
        "total_lines": total_lines,
        "files": [str(f) for f in files],
    }


def ingest(state: GraphState) -> GraphState:
    """LangGraph node: populate files + repo summary in the state."""
    summary = repo_summary(state["repo_path"])
    return {
        "files": summary["files"],
        "health": {
            "repo": summary["repo"],
            "py_files": summary["py_files"],
            "total_lines": summary["total_lines"],
        },
    }
