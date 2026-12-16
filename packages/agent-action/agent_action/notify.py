"""agent_action/notify.py — medium-confidence action: tell a human.

The code is not touched. The finding is written to notifications.log
(the reference build's behaviour) so a human can review it and decide
whether to fix it by hand. Returns the line written.
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agent_core.models import Finding


def format_notification(finding: "Finding") -> str:
    """One readable line for a finding, for the log or a chat message."""
    return (f"[NOTIFY] {finding.severity.upper()} {finding.rule_id} "
            f"{finding.rule_name} in {finding.file}:{finding.line} "
            f"(conf {finding.confidence:.2f}) — {finding.message}")


def notify(finding: "Finding",
           log_path: str | Path = "notifications.log") -> str:
    """Append the notification line to the log. Returns the line written."""
    line = format_notification(finding) + "\n"
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(line)
    return line.strip()
