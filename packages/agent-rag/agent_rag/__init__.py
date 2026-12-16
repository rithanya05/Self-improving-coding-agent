"""agent_rag — retrieval over the repo's own code.

`from agent_rag import build_index` is the entry point: index a repo
once, then retrieve(query, k=2) per finding for real code context
with file + line numbers. Backends: Chroma on disk by default,
TF-IDF fallback labelled as such, pgvector in production.
"""

from .chunking import chunk_file, chunk_repo
from .embeddings import HashEmbeddingFunction
from .retrieval import TfidfIndex, build_index

__all__ = [
    "build_index",
    "chunk_file",
    "chunk_repo",
    "TfidfIndex",
    "HashEmbeddingFunction",
]
