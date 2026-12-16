"""agent_graph/nodes/verify.py — the verify node.

Sixth node in the graph: the proof-of-exploit gate. An auto-fix
finding only keeps its action if the fix actually landed and the
result is sound:

  * the finding's file is in fixed_files (a fix was applied to it),
  * and the fixed file still compiles.

Anything else is demoted to notify with status "fix_failed" — a
human gets told instead of a PR claiming a fix that is not there.
Notify and log findings pass through untouched.

When apply_fixes was off there is no fixed copy to verify against,
so findings keep their triage actions; the act node will not open
PRs without apply_fixes either way.
"""

from __future__ import annotations

from pathlib import Path

from ..state import GraphState, to_findings
from .fix import _target_in_copy, verify_compiles

__all__ = ["verify"]


def verify(state: GraphState) -> GraphState:
    """LangGraph node: demote auto-fix findings whose fix did not land."""
    findings = to_findings(state)
    work_repo = state.get("work_repo")
    if not work_repo:
        return {"findings": [f.to_dict() for f in findings]}

    fixed = {str(Path(p)) for p in state.get("fixed_files", [])}
    compiles: dict[Path, bool] = {}

    for f in findings:
        if f.action != "auto-fix":
            continue
        target = _target_in_copy(Path(work_repo), state["repo_path"], f.file)
        if target is None or str(target) not in fixed:
            f.action = "notify"
            f.status = "fix_failed"
            continue
        if target not in compiles:
            ok, _ = verify_compiles(
                target.read_text(encoding="utf-8", errors="replace")
            )
            compiles[target] = ok
        if not compiles[target]:
            f.action = "notify"
            f.status = "fix_failed"

    return {"findings": [f.to_dict() for f in findings]}
