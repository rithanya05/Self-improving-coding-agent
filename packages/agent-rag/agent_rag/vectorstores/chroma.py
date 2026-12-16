"""agent_rag/vectorstores/chroma.py — ChromaDB-backed index.

The demo/default vector store: embedded, on-disk at .agent_chroma/,
using the offline hashed embeddings so nothing is downloaded and no
code leaves the machine. Labelled 'chroma' wherever reported.
"""

from __future__ import annotations

from pathlib import Path

from agent_core.models import CodeChunk

from ..embeddings.hashed import HashEmbeddingFunction, idf_weights

__all__ = ["ChromaIndex"]


class ChromaIndex:
    backend = "chroma"

    def __init__(
        self, chunks: list[CodeChunk], persist_dir: str | Path = ".agent_chroma"
    ):
        import chromadb  # optional dependency, imported on use

        self.client = chromadb.PersistentClient(path=str(persist_dir))
        # fresh collection per index build (demo-scale repos)
        try:
            self.client.delete_collection("agent")
        except Exception:
            pass
        self.collection = self.client.create_collection(
            "agent", embedding_function=HashEmbeddingFunction(idf=idf_weights(chunks))
        )
        self.chunks = chunks
        if chunks:
            self.collection.add(
                ids=[f"chunk-{i}" for i in range(len(chunks))],
                documents=[c.text for c in chunks],
                metadatas=[
                    {
                        "file": c.file,
                        "start_line": c.start_line,
                        "end_line": c.end_line,
                        "kind": c.kind,
                    }
                    for c in chunks
                ],
            )

    def retrieve(self, query: str, k: int = 2) -> list[dict]:
        if not self.chunks:
            return []
        res = self.collection.query(
            query_texts=[query], n_results=min(k, len(self.chunks))
        )
        out = []
        docs = res.get("documents", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        dists = res.get("distances", [[]])[0]
        for doc, meta, dist in zip(docs, metas, dists):
            out.append(
                {
                    "file": meta["file"],
                    "start_line": meta["start_line"],
                    "end_line": meta["end_line"],
                    "text": doc,
                    "kind": meta["kind"],
                    "score": round(1 - float(dist), 3) if dist is not None else None,
                }
            )
        return out
