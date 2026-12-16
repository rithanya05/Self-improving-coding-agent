"""agent_graph/nodes/learn.py — the learn node.

Last node in the graph: make the run durable and score the repo.
Every finding is persisted to SQLite (agent_core.storage) with its
final action and status, and the health score is computed from the
findings (agent_analytics).

The learning itself happens later, on feedback: when a human accepts
or rejects a fix, record_feedback() updates the per-rule precision
that the dashboard and the eval gate watch. This node is what gives
that loop something to learn from — without persisted findings, there
is no feedback history and precision-over-rounds cannot be measured.

Database path: state["db_path"], else AGENT_DB_PATH, else a
sqlite:/// DATABASE_URL, else "agent.db" in the current directory.
"""

from __future__ import annotations

import os

from agent_analytics import health_score
from agent_core.storage import connect, save_finding

from ..state import GraphState, to_findings

__all__ = ["learn"]


def _db_path(state: GraphState) -> str:
    if state.get("db_path"):
        return state["db_path"]
    if os.getenv("AGENT_DB_PATH"):
        return os.environ["AGENT_DB_PATH"]
    url = os.getenv("DATABASE_URL", "")
    if url.startswith("sqlite:///"):
        return url[len("sqlite:///") :]
    return "agent.db"


def learn(state: GraphState) -> GraphState:
    """LangGraph node: persist findings and compute the health score."""
    findings = to_findings(state)
    conn = connect(_db_path(state))
    try:
        for f in findings:
            save_finding(conn, f, repo=state["repo_path"])
        conn.commit()
    finally:
        conn.close()

    ingest_health = state.get("health", {})
    health = {
        **ingest_health,
        **health_score(findings, ingest_health.get("total_lines", 0)),
    }
    return {"health": health}
