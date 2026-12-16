"""agent_core — shared foundation (models + storage).

Public API: Finding and CodeChunk from models, and the SQLite
helpers from storage.
"""

from __future__ import annotations

from .models import CodeChunk, Finding
from .storage import (
    connect,
    get_all_rule_stats,
    get_rule_stats,
    list_findings,
    record_feedback,
    save_eval_run,
    save_finding,
)

__all__ = [
    "Finding",
    "CodeChunk",
    "connect",
    "save_finding",
    "list_findings",
    "record_feedback",
    "get_rule_stats",
    "get_all_rule_stats",
    "save_eval_run",
]
