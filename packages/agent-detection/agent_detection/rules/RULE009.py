"""agent_detection/rules/RULE009.py — RULE009 SQL injection by concatenation.

Flags a SQL string built by concatenation, f-string, %-formatting, or
`.format()` — any of them lets input break out of the query. The fix is
a parameterised query with `?` placeholders.

The check looks at assignments and at call arguments, so both
`query = "SELECT ..." + name` and `execute("SELECT ..." + name)` are
caught. (The reference build only checked assignments.) A plain SQL
string with no interpolation, and a parameterised query, are clean.
"""

from __future__ import annotations

import ast
import re

from agent_core.models import Finding

__all__ = ["RULE_ID", "RULE_NAME", "SEVERITY", "CONFIDENCE", "check"]

RULE_ID = "RULE009"
RULE_NAME = "sql-injection-concat"
SEVERITY = "critical"
CONFIDENCE = 0.86

_SQL = re.compile(r"\b(SELECT|INSERT|UPDATE|DELETE)\b", re.IGNORECASE)


def _snippet(lines: list[str], lineno: int) -> str:
    if 1 <= lineno <= len(lines):
        return lines[lineno - 1].strip()
    return ""


def _string_literals(node: ast.AST) -> list[str]:
    """String literal parts inside a concatenation / f-string / % expression."""
    out: list[str] = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            out.append(sub.value)
    return out


def _builds_sql(node: ast.AST) -> bool:
    """True when the expression interpolates values into a SQL string."""
    if isinstance(node, ast.JoinedStr):
        # An f-string with at least one interpolated value.
        if not any(isinstance(v, ast.FormattedValue) for v in node.values):
            return False
    elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod)):
        pass
    elif (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "format"
    ):
        pass
    else:
        return False
    return any(_SQL.search(lit) for lit in _string_literals(node))


def _finding(filename: str, lines: list[str], node: ast.AST) -> Finding:
    return Finding(
        file=filename,
        rule_id=RULE_ID,
        rule_name=RULE_NAME,
        line=node.lineno,
        col=node.col_offset,
        severity=SEVERITY,
        confidence=CONFIDENCE,
        message="SQL query built by string concatenation with user input",
        snippet=_snippet(lines, node.lineno),
        suggested_fix="Use a parameterised query with '?' placeholders",
    )


def check(tree: ast.AST, filename: str) -> list[Finding]:
    """Run RULE009 over a parsed module; returns SQL-injection findings."""
    try:
        with open(filename, encoding="utf-8", errors="ignore") as fh:
            lines = fh.read().splitlines()
    except OSError:
        lines = []

    findings: list[Finding] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and _builds_sql(node.value):
            findings.append(_finding(filename, lines, node))
        elif isinstance(node, ast.Call):
            for arg in node.args:
                if _builds_sql(arg):
                    findings.append(_finding(filename, lines, arg))
    return findings
