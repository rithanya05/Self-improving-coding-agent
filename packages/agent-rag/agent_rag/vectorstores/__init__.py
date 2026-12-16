"""agent_rag.vectorstores — Chroma (demo) and pgvector (production).

Imported lazily by the retriever so the optional dependencies
(chromadb, psycopg) are only needed for the backend you select.
"""

__all__ = ["ChromaIndex", "PgVectorIndex"]


def __getattr__(name: str):
    if name == "ChromaIndex":
        from .chroma import ChromaIndex

        return ChromaIndex
    if name == "PgVectorIndex":
        from .pgvector import PgVectorIndex

        return PgVectorIndex
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
