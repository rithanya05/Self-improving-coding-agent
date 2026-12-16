"""agent_rag/chunking/chunker.py — split code into retrievable chunks.

One chunk per top-level function/class, with real file + line
numbers, so retrieved context can be cited precisely. Files with no
top-level definitions become a single module chunk; unparseable
files fall back to a capped whole-file chunk instead of crashing
the scan.
"""

from __future__ import annotations

import ast
from pathlib import Path

from agent_core.models import CodeChunk

__all__ = ["chunk_file", "chunk_repo", "SKIP_DIRS"]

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


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def chunk_file(path: str | Path) -> list[CodeChunk]:
    """Split a .py file into function/class/module chunks."""
    path = Path(path)
    source = _read(path)
    try:
        tree = ast.parse(source)
    except Exception:
        return [
            CodeChunk(
                file=str(path),
                start_line=1,
                end_line=len(source.splitlines()),
                text=source[:2000],
                kind="module",
            )
        ]
    lines = source.splitlines()
    chunks: list[CodeChunk] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            end = getattr(node, "end_lineno", node.lineno)
            text = "\n".join(lines[node.lineno - 1 : end])
            kind = (
                "function"
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                else "class"
            )
            chunks.append(
                CodeChunk(
                    file=str(path),
                    start_line=node.lineno,
                    end_line=end,
                    text=text,
                    kind=kind,
                )
            )
    if not chunks:
        chunks.append(
            CodeChunk(
                file=str(path),
                start_line=1,
                end_line=len(lines),
                text=source,
                kind="module",
            )
        )
    return chunks


def chunk_repo(repo_path: str | Path) -> list[CodeChunk]:
    """Chunk every .py file in a repo (skipping venvs/caches)."""
    root = Path(repo_path)
    chunks: list[CodeChunk] = []
    for f in sorted(root.rglob("*.py")):
        if any(part in SKIP_DIRS for part in f.parts):
            continue
        chunks.extend(chunk_file(f))
    return chunks
