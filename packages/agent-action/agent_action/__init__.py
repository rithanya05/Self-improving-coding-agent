"""agent_action — calibrated action (module 4).

The graph's "act" node calls act() here. One finding in, one action out:
high confidence opens a fix PR, medium notifies a human, low is silently
logged — and every action is written to the audit trail.
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from .audit_log import record_action, silent_log
from .calibration import (
    ACTIONS,
    AUTO_FIX_THRESHOLD,
    NOTIFY_THRESHOLD,
    action_for,
    is_auto_fixable,
)
from .github_pr import create_fix_branch, open_pr
from .notify import format_notification, notify

if TYPE_CHECKING:
    from agent_core.models import Finding

__all__ = [
    "act",
    "action_for",
    "is_auto_fixable",
    "create_fix_branch",
    "open_pr",
    "notify",
    "format_notification",
    "silent_log",
    "record_action",
    "ACTIONS",
    "AUTO_FIX_THRESHOLD",
    "NOTIFY_THRESHOLD",
]


def act(finding: "Finding", repo_path: str | Path, repo: str | None = None,
        verified: bool = False, workdir: str | Path = ".",
        auto_fix_threshold: float = AUTO_FIX_THRESHOLD,
        notify_threshold: float = NOTIFY_THRESHOLD) -> dict:
    """Route one finding to its calibrated action. Returns the action record.

    The proof-of-exploit gate applies first: an unverified auto-fix
    candidate falls back to notify, however high the confidence.
    `repo` is "owner/name" for opening the PR; without it, the fix is
    branched and committed locally only (the reference build's behaviour).
    Every action is recorded in the audit trail.
    """
    workdir = Path(workdir)
    action = action_for(finding.confidence,
                        auto_fix_threshold, notify_threshold)
    if action == "auto-fix" and not is_auto_fixable(finding.confidence, verified):
        action = "notify"
    finding.action = action

    if action == "auto-fix":
        result = create_fix_branch(repo_path, finding)
        if result.get("committed") and repo:
            result["pr"] = open_pr(repo, result["branch"], finding)
        finding.status = "fixed"
        detail = {"branch": result.get("branch"),
                  "committed": result.get("committed"),
                  "pushed": result.get("pushed"),
                  "pr": result.get("pr")}
        record_action(finding, action, detail, workdir / "audit.jsonl")
        return {"action": action, **result}

    if action == "notify":
        message = notify(finding, workdir / "notifications.log")
        finding.status = "notified"
        record_action(finding, action, {}, workdir / "audit.jsonl")
        return {"action": action, "message": message}

    message = silent_log(finding, workdir / "agent.log")
    finding.status = "logged"
    record_action(finding, action, {}, workdir / "audit.jsonl")
    return {"action": action, "message": message}
