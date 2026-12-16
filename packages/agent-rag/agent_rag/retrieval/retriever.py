"""agent_rag/retrieval/retriever.py — build an index, retrieve chunks.

Backend selection (AGENT_RAG env, default "auto"):
  * "chroma"   — ChromaDB on disk (.agent_chroma/), offline embeddings.
  * "pgvector" — PostgreSQL + pgvector (production).
  * "tfidf"    — local TF-IDF + in-memory index, clearly labelled.
  * "auto"     — try Chroma, fall back to TF-IDF, and say so.

Every backend returns the same shape: chunk dicts (file, start_line,
end_line, text, kind) plus a score, top-k for the query. The graph's
retrieve node asks for k=2 per finding.
"""

from __future__ import annotations

import math
import os
from collections import Counter
from pathlib import Path

from agent_core.models import CodeChunk

from ..chunking.chunker import chunk_repo
from ..embeddings.hashed import tokens

__all__ = ["TfidfIndex", "build_index"]


class TfidfIndex:
    """Local TF-IDF + in-memory index. Labelled 'tfidf' wherever reported."""

    backend = "tfidf"

    def __init__(self, chunks: list[CodeChunk]):
        self.chunks = chunks
        self.df: Counter = Counter()
        for c in chunks:
            for t in set(tokens(c.text)):
                self.df[t] += 1
        self.n = max(len(chunks), 1)

    def retrieve(self, query: str, k: int = 2) -> list[dict]:
        q = Counter(tokens(query))
        scored = []
        for c in self.chunks:
            toks = Counter(tokens(c.text))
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


def build_index(
    repo_path: str | Path,
    backend: str | None = None,
    persist_dir: str | Path = ".agent_chroma",
):
    """Build the RAG index over a repo. Returns (index, backend_used)."""
    backend = backend or os.environ.get("AGENT_RAG", "auto")
    chunks = chunk_repo(repo_path)
    if backend == "tfidf":
        return TfidfIndex(chunks), "tfidf"
    if backend == "chroma":
        from ..vectorstores.chroma import ChromaIndex

        return ChromaIndex(chunks, persist_dir), "chroma"
    if backend == "pgvector":
        from ..vectorstores.pgvector import PgVectorIndex

        return PgVectorIndex(chunks), "pgvector"
    # auto: try Chroma, fall back to TF-IDF (and say so)
    try:
        from ..vectorstores.chroma import ChromaIndex

        return ChromaIndex(chunks, persist_dir), "chroma"
    except Exception as e:
        print(f"[RAG] ChromaDB unavailable ({e}); using local TF-IDF fallback.")
        return TfidfIndex(chunks), "tfidf"
