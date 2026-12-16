"""agent_detection/rules/RULE005.py — RULE005 mutable default argument.

Flags a mutable literal (`[]`, `{}`, or `{1, 2}`) — or a call to
`list()`, `dict()`, or `set()` — as a function default. The default
expression is evaluated once, when the function is defined, so the one
object is shared across every call: items appended in one call are
still there in the next. The fix is a `None` default with a fresh
object created inside the function.

Any other call (like `default_factory()`) is not flagged — this rule
does not guess whether an arbitrary call returns something mutable.

Small extension over the reference build: keyword-only defaults
(`def f(*, x=[])`) are checked too. The reference only looked at
positional arguments.
"""

from __future__ import annotations

import ast

from agent_core.models import Finding

__all__ = ["RULE_ID", "RULE_NAME", "SEVERITY", "CONFIDENCE", "check"]

RULE_ID = "RULE005"
RULE_NAME = "mutable-default"
SEVERITY = "high"
CONFIDENCE = 0.92

_MUTABLE = (ast.List, ast.Dict, ast.Set)
_MUTABLE_CALLS = {"list", "dict", "set"}


def _is_mutable_default(default: ast.AST) -> bool:
    if isinstance(default, _MUTABLE):
        return True
    return (
        isinstance(default, ast.Call)
        and isinstance(default.func, ast.Name)
        and default.func.id in _MUTABLE_CALLS
    )


def _snippet(lines: list[str], lineno: int) -> str:
    if 1 <= lineno <= len(lines):
        return lines[lineno - 1].strip()
    return ""


def _finding(filename: str, lines: list[str], node: ast.AST, name: str) -> Finding:
    return Finding(
        file=filename,
        rule_id=RULE_ID,
        rule_name=RULE_NAME,
        line=node.lineno,
        col=node.col_offset,
        severity=SEVERITY,
        confidence=CONFIDENCE,
        message=f"Mutable default argument '{name}=[]' is shared across calls",
        snippet=_snippet(lines, node.lineno),
        suggested_fix="Change default to None and create a fresh list inside the function",
    )


def check(tree: ast.AST, filename: str) -> list[Finding]:
    """Run RULE005 over a parsed module; returns mutable-default findings."""
    try:
        with open(filename, encoding="utf-8", errors="ignore") as fh:
            lines = fh.read().splitlines()
    except OSError:
        lines = []

    findings: list[Finding] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        # Positional defaults align with the tail of posonly + positional args.
        all_args = node.args.posonlyargs + node.args.args
        defaults = node.args.defaults
        for arg, default in zip(all_args[len(all_args) - len(defaults) :], defaults):
            if _is_mutable_default(default):
                findings.append(_finding(filename, lines, node, arg.arg))
        # Keyword-only defaults align one-to-one with kwonlyargs.
        for arg, default in zip(node.args.kwonlyargs, node.args.kw_defaults):
            if default is not None and _is_mutable_default(default):
                findings.append(_finding(filename, lines, node, arg.arg))
    return findings
