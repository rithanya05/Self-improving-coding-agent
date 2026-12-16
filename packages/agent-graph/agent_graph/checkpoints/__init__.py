"""agent_graph/checkpoints — LangGraph state persistence.

A checkpointer saves the graph state after every node, keyed by
thread_id. That buys three things:

  * Resume: a scan that crashes mid-graph restarts from the last
    completed node instead of from ingest.
  * Inspection: the state after each node can be read back, which is
    how you debug why triage demoted a finding.
  * Human-in-the-loop: the graph can pause before the act node and
    wait for approval before an auto-fix PR is opened.

This is new design — the reference build compiles the graph without a
checkpointer. Checkpointing also needs a thread_id at invoke time:

    graph.invoke(state, {"configurable": {"thread_id": repo_name}})

Backends, chosen by AGENT_CHECKPOINTER (default "memory"):

  * memory — in-process, gone on restart. Dev default.
  * sqlite — persistent file (AGENT_CHECKPOINT_DB, default
    "checkpoints.db"). Needs the langgraph-checkpoint-sqlite package;
    if it is not installed this falls back to memory and logs a
    warning rather than raising.
  * none — no persistence; the graph still runs.
"""
from __future__ import annotations

import os
import sqlite3

from agent_core.logging import get_logger

__all__ = ["get_checkpointer", "checkpointer_status"]

log = get_logger("checkpoints")

_KINDS = ("memory", "sqlite", "none")


def _requested(kind: str | None) -> str:
    kind = (kind or os.getenv("AGENT_CHECKPOINTER", "memory")).strip().lower()
    if kind not in _KINDS:
        raise ValueError(
            f"unknown checkpointer {kind!r}; expected one of {_KINDS}")
    return kind


def _memory_saver():
    from langgraph.checkpoint.memory import MemorySaver

    return MemorySaver()


def get_checkpointer(kind: str | None = None, db_path: str | None = None):
    """Return a LangGraph checkpointer, or None for kind="none".

    Pass the result to graph.compile(checkpointer=...).
    """
    kind = _requested(kind)
    if kind == "none":
        return None
    if kind == "memory":
        return _memory_saver()
    # sqlite
    try:
        from langgraph.checkpoint.sqlite import SqliteSaver
    except ImportError:
        log.warning(
            "AGENT_CHECKPOINTER=sqlite but langgraph-checkpoint-sqlite "
            "is not installed; falling back to in-memory checkpoints "
            "(state will not survive a restart)")
        return _memory_saver()
    path = db_path or os.getenv("AGENT_CHECKPOINT_DB", "checkpoints.db")
    conn = sqlite3.connect(path, check_same_thread=False)
    return SqliteSaver(conn)


def checkpointer_status(kind: str | None = None) -> dict:
    """Honest report of what checkpointing will actually do."""
    requested = _requested(kind)
    if requested == "sqlite":
        try:
            import langgraph.checkpoint.sqlite  # noqa: F401

            effective, persistent = "sqlite", True
        except ImportError:
            effective, persistent = "memory (fallback)", False
    elif requested == "memory":
        effective, persistent = "memory", False
    else:
        effective, persistent = "none", False
    return {
        "requested": requested,
        "effective": effective,
        "persistent": persistent,
    }
