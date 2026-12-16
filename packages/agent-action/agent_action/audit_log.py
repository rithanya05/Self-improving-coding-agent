"""agent_action/audit_log.py — low-confidence action + the audit trail.

Two jobs, one file. Low confidence (< 0.60) findings are silently logged
(the reference build's behaviour, log file renamed agent.log). And every
action the package takes — auto-fix, notify, or log — is recorded as one
JSON object per line in audit.jsonl, so the full history stays queryable:
which finding, which action, when, and what happened.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from agent_core.models import Finding


def silent_log(finding: "Finding", log_path: str | Path = "agent.log") -> str:
    """Append a low-confidence finding to the silent log. Returns the line."""
    line = (f"[LOG] {finding.rule_id} {finding.file}:{finding.line} "
            f"(conf {finding.confidence:.2f}) — {finding.message}\n")
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(line)
    return line.strip()


def record_action(finding: "Finding", action: str,
                  detail: dict[str, Any] | None = None,
                  audit_path: str | Path = "audit.jsonl") -> dict[str, Any]:
    """Record one action in the audit trail. Returns the record written."""
    record: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "rule_id": finding.rule_id,
        "file": finding.file,
        "line": finding.line,
        "confidence": finding.confidence,
        "action": action,
        "detail": detail or {},
    }
    path = Path(audit_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")
    return record
