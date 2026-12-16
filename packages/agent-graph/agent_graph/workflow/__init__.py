"""agent_graph/workflow — wiring the eight nodes into the LangGraph.

    ingest -> detect -> retrieve -> triage -> fix -> verify -> act -> learn

build_graph() compiles the graph with a checkpointer (memory by
default; AGENT_CHECKPOINTER=sqlite for persistence across restarts,
=none to disable). Checkpointing needs a thread_id at invoke time —
run_scan() supplies one from the repo name, so repeated scans of the
same repo share a thread and their state history stays inspectable.

run_scan() is the entry point the API, CLI and dashboard call. Fixes
are only applied when apply_fixes=True, and even then only on a copy
of the repo (see nodes/fix.py); the default scan is read-only apart
from logs, the audit trail, and the findings database.
"""
from __future__ import annotations

from pathlib import Path

from langgraph.graph import END, StateGraph

from ..checkpoints import get_checkpointer
from ..nodes import NODES
from ..state import NODE_ORDER, GraphState

__all__ = ["build_graph", "run_scan"]


def build_graph(checkpointer=None):
    """Compile the eight-node graph. Raises if a node is missing —
    wiring a partial graph silently would scan with steps skipped."""
    missing = [name for name in NODE_ORDER if name not in NODES]
    if missing:
        raise RuntimeError(f"cannot build graph, missing nodes: {missing}")

    graph = StateGraph(GraphState)
    for name in NODE_ORDER:
        graph.add_node(name, NODES[name])
    graph.set_entry_point(NODE_ORDER[0])
    for current, nxt in zip(NODE_ORDER, NODE_ORDER[1:]):
        graph.add_edge(current, nxt)
    graph.add_edge(NODE_ORDER[-1], END)

    if checkpointer is None:
        checkpointer = get_checkpointer()
    return graph.compile(checkpointer=checkpointer)


def run_scan(repo_path: str, apply_fixes: bool = False, **overrides) -> dict:
    """Run the full workflow on a repo. Returns the final state.

    Extra keyword arguments land in the initial state — github_repo,
    workdir and db_path are the ones the nodes read.
    """
    app = build_graph()
    initial = {"repo_path": str(repo_path), "apply_fixes": apply_fixes,
               **overrides}
    config = {"configurable": {"thread_id": Path(repo_path).name}}
    return dict(app.invoke(initial, config))
