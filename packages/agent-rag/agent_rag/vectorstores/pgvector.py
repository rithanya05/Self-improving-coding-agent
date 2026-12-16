"""agent_rag/vectorstores/pgvector.py — PostgreSQL + pgvector index.

The production vector store: same chunks, same hashed embeddings,
but in the production database next to findings/feedback instead of
an embedded folder. Labelled 'pgvector' wherever reported.

Requirements (production only — the demo runs on Chroma/TF-IDF):
  * PostgreSQL with the pgvector extension installed,
  * psycopg installed (`pip install "psycopg[binary]"`),
  * DATABASE_URL pointing at it.

Note on dimensions: hashed embeddings are 4096-wide, above
pgvector's 2000-dimension limit for HNSW/IVFFlat indexes, so
queries here are exact scans — fine at repo scale, and the reason
a smaller embedding model would be the production upgrade.
"""

from __future__ import annotations

import os

from agent_core.models import CodeChunk

from ..embeddings.hashed import HashEmbeddingFunction, idf_weights

__all__ = ["PgVectorIndex"]

SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS code_chunks (
    id INTEGER PRIMARY KEY,
    file TEXT, start_line INTEGER, end_line INTEGER,
    kind TEXT, text TEXT,
    embedding vector(4096)
);
"""


class PgVectorIndex:
    backend = "pgvector"

    def __init__(self, chunks: list[CodeChunk], database_url: str | None = None):
        try:
            import psycopg
        except ImportError as e:
            raise RuntimeError(
                'pgvector backend needs psycopg: pip install "psycopg[binary]"'
            ) from e
        url = database_url or os.environ.get("DATABASE_URL", "")
        if not url:
            raise RuntimeError(
                "pgvector backend needs DATABASE_URL "
                "(postgresql://user:pass@host:5432/db)"
            )
        self._embed = HashEmbeddingFunction(idf=idf_weights(chunks))
        self.chunks = chunks
        self.conn = psycopg.connect(url)
        with self.conn.cursor() as cur:
            cur.execute(SCHEMA)
            cur.execute("DELETE FROM code_chunks")
            vectors = self._embed([c.text for c in chunks])
            for i, (c, vec) in enumerate(zip(chunks, vectors)):
                cur.execute(
                    "INSERT INTO code_chunks VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    (
                        i,
                        c.file,
                        c.start_line,
                        c.end_line,
                        c.kind,
                        c.text,
                        "[" + ",".join(str(x) for x in vec) + "]",
                    ),
                )
        self.conn.commit()

    def retrieve(self, query: str, k: int = 2) -> list[dict]:
        if not self.chunks:
            return []
        vec = self._embed.embed_query([query])[0]
        literal = "[" + ",".join(str(x) for x in vec) + "]"
        with self.conn.cursor() as cur:
            cur.execute(
                """SELECT file, start_line, end_line, kind, text,
                          1 - (embedding <=> %s::vector) AS score
                   FROM code_chunks
                   ORDER BY embedding <=> %s::vector
                   LIMIT %s""",
                (literal, literal, k),
            )
            rows = cur.fetchall()
        return [
            {
                "file": r[0],
                "start_line": r[1],
                "end_line": r[2],
                "kind": r[3],
                "text": r[4],
                "score": round(float(r[5]), 3),
            }
            for r in rows
        ]
