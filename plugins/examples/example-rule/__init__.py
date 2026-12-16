"""example-rule — a sample plugin rule (RULE101: print in production).

Copy this folder to start your own plugin: change RULE_ID (101 and
up), write check(tree, filename) returning Finding objects, and add
an entry to plugins/registry.yaml. That is the whole contract.
"""
from __future__ import annotations

import ast
from pathlib import Path

from agent_core.models import Finding

RULE_ID = "RULE101"
RULE_NAME = "print-statement"
SEVERITY = "low"
CONFIDENCE = 0.80


def check(tree: ast.AST, filename: str) -> list[Finding]:
    """Flag print() calls — production code should log, not print.
    (Scripts and CLIs legitimately print, hence low severity and
    notify-level confidence: a human decides.)"""
    try:
        lines = Path(filename).read_text(
            encoding="utf-8", errors="replace").splitlines()
    except Exception:
        lines = []
    findings = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "print"):
            findings.append(Finding(
                rule_id=RULE_ID, rule_name=RULE_NAME, file=filename,
                line=node.lineno, severity=SEVERITY,
                confidence=CONFIDENCE,
                message="print() in production code; use logging instead",
                snippet=lines[node.lineno - 1].strip()
                if node.lineno <= len(lines) else "",
                suggested_fix="Replace print() with logging.getLogger(__name__).info(...)",
            ))
    return findings
