"""agent_graph.nodes — one file per LangGraph node.

Node order: ingest -> detect -> retrieve -> triage -> fix -> verify ->
act -> learn. Each module exposes one node function, named after the
file, taking and returning GraphState; workflow.py wires them together.

Like the rule registry, a node module that does not exist yet — or
exists but does not define its function yet — is skipped, so the
package imports while nodes are still being written one by one. A
broken import *inside* an existing node module still raises.
"""

import importlib

_NODE_MODULES = (
    "ingest",
    "detect",
    "retrieve",
    "triage",
    "fix",
    "verify",
    "act",
    "learn",
)


def _load():
    nodes = {}
    for name in _NODE_MODULES:
        try:
            module = importlib.import_module(f"agent_graph.nodes.{name}")
        except ModuleNotFoundError as e:
            if e.name != f"agent_graph.nodes.{name}":
                raise
            continue
        fn = getattr(module, name, None)
        if callable(fn):
            nodes[name] = fn
    return nodes


NODES = _load()


def get_node(name):
    """Return the node function for a name, or None if not written yet."""
    return NODES.get(name)


def node_names():
    """Names of the nodes that exist so far, in flow order."""
    return [name for name in _NODE_MODULES if name in NODES]


__all__ = ["NODES", "get_node", "node_names"]
