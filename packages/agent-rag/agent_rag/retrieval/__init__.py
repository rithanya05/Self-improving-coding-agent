"""agent_rag.retrieval — index building and retrieval."""

from .retriever import TfidfIndex, build_index

__all__ = ["TfidfIndex", "build_index"]
