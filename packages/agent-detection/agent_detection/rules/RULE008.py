"""agent_detection/rules/RULE008.py — RULE008 division by literal zero.

Flags `/`, `//`, or `%` with a literal zero divisor — it always raises
ZeroDivisionError at runtime, so the code can never have run
successfully. `divmod(x, 0)` is flagged too: same guaranteed crash.

A variable divisor (`x / y`) is not flagged — this rule does not guess
what `y` holds at runtime.
"""

from __future__ import annotations

import ast

from agent_core.models import Finding

__all__ = ["RULE_ID", "RULE_NAME", "SEVERITY", "CONFIDENCE", "check"]

RULE_ID = "RULE008"
RULE_NAME = "division-by-zero"
SEVERITY = "critical"
CONFIDENCE = 0.98

_DIV_OPS = (ast.Div, ast.Mod, ast.FloorDiv)


def _snippet(lines: list[str], lineno: int) -> str:
    if 1 <= lineno <= len(lines):
        return lines[lineno - 1].strip()
    return ""


def _is_zero(node: ast.AST) -> bool:
    """True for a literal zero: 0, 0.0, -0, +0."""
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        node = node.operand
    return isinstance(node, ast.Constant) and node.value == 0


def _finding(filename: str, lines: list[str], node: ast.AST) -> Finding:
    return Finding(
        file=filename,
        rule_id=RULE_ID,
        rule_name=RULE_NAME,
        line=node.lineno,
        col=node.col_offset,
        severity=SEVERITY,
        confidence=CONFIDENCE,
        message="Division by literal zero will always raise ZeroDivisionError",
        snippet=_snippet(lines, node.lineno),
        suggested_fix="Replace the zero divisor with a guarded value",
    )


def check(tree: ast.AST, filename: str) -> list[Finding]:
    """Run RULE008 over a parsed module; returns division-by-zero findings."""
    try:
        with open(filename, encoding="utf-8", errors="ignore") as fh:
            lines = fh.read().splitlines()
    except OSError:
        lines = []

    findings: list[Finding] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, _DIV_OPS):
            if _is_zero(node.right):
                findings.append(_finding(filename, lines, node))
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "divmod"
            and len(node.args) >= 2
            and _is_zero(node.args[1])
        ):
            findings.append(_finding(filename, lines, node))
    return findings
