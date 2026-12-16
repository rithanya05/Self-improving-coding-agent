"""agent_graph/nodes/act.py — the act node.

Seventh node in the graph: carry out the calibrated action for every
finding via agent_action.act() — auto-fix branch/commit (and PR when
a GitHub repo is configured), notification, or silent log, each
recorded in the audit trail.

This node is a thin wrapper; the routing logic lives in agent-action.
Its one real decision is the `verified` flag: only an auto-fix
finding that survived the verify node (apply_fixes on, fixed copy
present) counts as verified. Anything else is passed unverified, and
agent_action's proof-of-exploit gate demotes it to notify — so a
scan run without apply_fixes can never open a PR, however confident
the rules were.

The GitHub repo slug ("owner/name") comes from state["github_repo"]
or AGENT_GITHUB_REPO; without it, fixes are branched and committed
locally in the work copy only. Logs and the audit trail land in
state["workdir"] (default: current directory).
"""

from __future__ import annotations

import os

from agent_action import act as act_on_finding

from ..state import GraphState, to_findings

__all__ = ["act"]


def act(state: GraphState) -> GraphState:
    """LangGraph node: execute each finding's calibrated action."""
    findings = to_findings(state)
    work_repo = state.get("work_repo") or state["repo_path"]
    repo = state.get("github_repo") or os.getenv("AGENT_GITHUB_REPO") or None
    workdir = state.get("workdir", ".")
    fixes_verified = bool(state.get("apply_fixes") and state.get("work_repo"))

    actions = []
    for f in findings:
        verified = fixes_verified and f.action == "auto-fix"
        actions.append(
            act_on_finding(f, work_repo, repo=repo, verified=verified, workdir=workdir)
        )

    return {"findings": [f.to_dict() for f in findings], "actions": actions}
