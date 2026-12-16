"""agent_core/models — shared data models for the agent.

Public API: Finding (one bug found in one file) and CodeChunk (a
slice of source handed to the LLM and RAG).
"""

from __future__ import annotations

from .chunks import CodeChunk
from .finding import Finding

__all__ = ["Finding", "CodeChunk"]
