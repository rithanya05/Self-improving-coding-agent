"""agent_detection/rules/RULE011.py — RULE011 unclosed file.

Flags `f = open(...)` when no `f.close()` appears in the same scope.
An unclosed file leaks the descriptor and may lose buffered writes;
the fix is `with open(...) as f:` or an explicit close.

Not flagged, by construction:
  * `with open(...) as f:` — the context manager closes it.
  * `return open(...)` — ownership passes to the caller.
  * `self.f = open(...)` — attribute-held files are usually closed in
    another method, so flagging them would false-positive often.
"""

from __future__ import annotations

import ast

from agent_core.models import Finding

__all__ = ["RULE_ID", "RULE_NAME", "SEVERITY", "CONFIDENCE", "check"]

RULE_ID = "RULE011"
RULE_NAME = "unclosed-file"
SEVERITY = "medium"
CONFIDENCE = 0.85


def _snippet(lines: list[str], lineno: int) -> str:
    if 1 <= lineno <= len(lines):
        return lines[lineno - 1].strip()
    return ""


def _is_open_call(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "open"
    )


def _is_closed(var: str, root: ast.AST) -> bool:
    """True when a `var.close()` call appears anywhere under root."""
    return any(
        isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and n.func.attr == "close"
        and isinstance(n.func.value, ast.Name)
        and n.func.value.id == var
        for n in ast.walk(root)
    )


class _UnclosedFileVisitor(ast.NodeVisitor):
    """Collect `x = open(...)` candidates per scope; report unclosed ones."""

    def __init__(self, file: str, lines: list[str]):
        self.file = file
        self.lines = lines
        self.findings: list[Finding] = []
        self.scopes: list[list[tuple[str, ast.AST]]] = []

    def _emit(self, opens: list[tuple[str, ast.AST]], root: ast.AST) -> None:
        for var, node in opens:
            if _is_closed(var, root):
                continue
            line = getattr(node, "lineno", 1)
            self.findings.append(
                Finding(
                    file=self.file,
                    rule_id=RULE_ID,
                    rule_name=RULE_NAME,
                    line=line,
                    col=getattr(node, "col_offset", 0),
                    severity=SEVERITY,
                    confidence=CONFIDENCE,
                    message="File opened with open() is never closed",
                    snippet=_snippet(self.lines, line),
                    suggested_fix="Close the file, or use 'with open(...) as f:'",
                )
            )

    def visit_Assign(self, node: ast.Assign) -> None:
        if _is_open_call(node.value) and self.scopes:
            for target in node.targets:
                if isinstance(target, ast.Name):
                    self.scopes[-1].append((target.id, node))
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        self.scopes.append([])
        self.generic_visit(node)
        opens = self.scopes.pop()
        self._emit(opens, node)

    visit_AsyncFunctionDef = visit_FunctionDef


def check(tree: ast.AST, filename: str) -> list[Finding]:
    """Run RULE011 over a parsed module; returns unclosed-file findings."""
    try:
        with open(filename, encoding="utf-8", errors="ignore") as fh:
            lines = fh.read().splitlines()
    except OSError:
        lines = []

    visitor = _UnclosedFileVisitor(filename, lines)
    visitor.scopes.append([])
    visitor.visit(tree)
    module_opens = visitor.scopes.pop()
    visitor._emit(module_opens, tree)
    return visitor.findings
