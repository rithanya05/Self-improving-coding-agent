"""agent_detection/rules/RULE002.py — RULE002 eval / exec.

Flags a call to the builtin `eval()` or `exec()` on untrusted input —
both execute arbitrary code. The safe replacement for `eval()` is
`ast.literal_eval()`; `exec()` has no safe equivalent and should be
removed.

Only bare calls are flagged: `x.eval(...)` (a method) is not, and
`eval` used as a value without being called is not. A local function
named `eval` would still be flagged — same limitation as the reference
build, and vanishingly rare in real code.
"""

from __future__ import annotations

import ast

from agent_core.models import Finding

__all__ = ["RULE_ID", "RULE_NAME", "SEVERITY", "CONFIDENCE", "check"]

RULE_ID = "RULE002"
RULE_NAME = "eval-exec"
SEVERITY = "high"
CONFIDENCE = 0.88

_MESSAGES = {
    "eval": (
        "eval() on untrusted input can execute arbitrary code",
        "Use ast.literal_eval() for safe literal parsing",
    ),
    "exec": (
        "exec() on untrusted input can execute arbitrary code",
        "Remove the exec() call; there is no safe equivalent like ast.literal_eval()",
    ),
}


def _snippet(lines: list[str], lineno: int) -> str:
    if 1 <= lineno <= len(lines):
        return lines[lineno - 1].strip()
    return ""


def check(tree: ast.AST, filename: str) -> list[Finding]:
    """Run RULE002 over a parsed module; returns eval/exec findings."""
    try:
        with open(filename, encoding="utf-8", errors="ignore") as fh:
            lines = fh.read().splitlines()
    except OSError:
        lines = []

    findings: list[Finding] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Name) and func.id in _MESSAGES):
            continue
        message, fix = _MESSAGES[func.id]
        findings.append(
            Finding(
                file=filename,
                rule_id=RULE_ID,
                rule_name=RULE_NAME,
                line=node.lineno,
                col=node.col_offset,
                severity=SEVERITY,
                confidence=CONFIDENCE,
                message=message,
                snippet=_snippet(lines, node.lineno),
                suggested_fix=fix,
            )
        )
    return findings
