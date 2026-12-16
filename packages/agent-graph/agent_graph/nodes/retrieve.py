"""agent_graph/nodes/retrieve.py — the retrieve node.

Third node in the graph: for each finding, pull the most relevant
code chunks from the repo and attach them as rag_context, so the
triage LLM judges the finding with surrounding code in view instead
of one isolated line. Top-2 chunks per finding, as in the reference
build.

The index here is local TF-IDF over function/class chunks — zero
dependencies, labelled "tfidf" wherever reported. It lives in the
node for now; the ChromaDB backend moves in with an agent-rag package
later. Set AGENT_ENABLE_RAG=0 to skip retrieval entirely (findings
pass through with empty context, backend reported as "disabled").
"""

from __future__ import annotations

import ast
import math
import re
from collections import Counter
from pathlib import Path

from agent_core.feature_flags import FLAGS
from agent_core.models import CodeChunk

from ..state import GraphState, to_findings

__all__ = ["retrieve", "chunk_file", "TfidfIndex"]


def chunk_file(path: str | Path) -> list[CodeChunk]:
    """Split a .py file into function/class/module chunks with line numbers."""
    path = Path(path)
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    try:
        tree = ast.parse(source)
    except SyntaxError:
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
            chunks.append(
                CodeChunk(
                    file=str(path),
                    start_line=node.lineno,
                    end_line=end,
                    text=text,
                    kind="function"
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    else "class",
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


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", text.lower())


class TfidfIndex:
    """Local TF-IDF + in-memory index. Labelled 'tfidf' wherever reported."""

    backend = "tfidf"

    def __init__(self, chunks: list[CodeChunk]):
        self.chunks = chunks
        self.df: Counter = Counter()
        for c in chunks:
            for t in set(_tokens(c.text)):
                self.df[t] += 1
        self.n = max(len(chunks), 1)

    def retrieve(self, query: str, k: int = 2) -> list[dict]:
        q = Counter(_tokens(query))
        scored = []
        for c in self.chunks:
            toks = Counter(_tokens(c.text))
            score = 0.0
            for term, qc in q.items():
                if term in toks:
                    idf = math.log(1 + self.n / (1 + self.df[term]))
                    score += qc * toks[term] * idf
            scored.append((score, c))
        scored.sort(key=lambda x: -x[0])
        out = []
        for score, c in scored[:k]:
            d = c.to_dict()
            d["score"] = round(score, 3)
            out.append(d)
        return out


def retrieve(state: GraphState) -> GraphState:
    """LangGraph node: attach top-2 rag_context chunks to each finding."""
    findings = to_findings(state)
    if not FLAGS.rag:
        return {"findings": [f.to_dict() for f in findings], "rag_backend": "disabled"}
    chunks: list[CodeChunk] = []
    for path in state.get("files", []):
        chunks.extend(chunk_file(path))
    index = TfidfIndex(chunks)
    for f in findings:
        query = f"{f.rule_name} {f.message} {f.snippet}"
        f.rag_context = index.retrieve(query, k=2)
    return {"findings": [f.to_dict() for f in findings], "rag_backend": index.backend}
