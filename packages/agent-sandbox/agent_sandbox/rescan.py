"""agent_sandbox/rescan.py — did the fix actually remove the bug?

Re-runs the detection rules on the fixed file. The finding's rule
must no longer fire on that file; other rules firing (including new
ones the fix introduced, like bare-except -> broad-except) are
reported, not hidden.
"""

from __future__ import annotations

import ast
from pathlib import Path

from agent_detection.registry import all_rules

__all__ = ["rescan_file", "rule_still_fires"]


def rescan_file(path: str | Path) -> list[dict]:
    """All findings the rules produce on one file, as dicts."""
    path = Path(path)
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return [
            {
                "rule_id": "RULE000",
                "rule_name": "syntax-error",
                "file": str(path),
                "line": 0,
            }
        ]
    findings = []
    for rule in all_rules():
        findings.extend(f.to_dict() for f in rule.check(tree, str(path)))
    return findings


def rule_still_fires(path: str | Path, rule_id: str) -> bool:
    return any(f["rule_id"] == rule_id for f in rescan_file(path))
