"""agent_detection/rules/RULE007.py — RULE007 unused variable.

Flags a variable that is assigned but never loaded again. Function
locals are judged against the names loaded in that function; a
module-level variable counts as used if it is loaded anywhere in the
file, including inside functions (same module-scope fix as RULE001).

Deliberately not flagged:
  * Names starting with `_` — the conventional "intentionally unused".
  * Imported names — those are RULE004's job, not this rule's.
  * Function arguments — unused parameters are a different concern.
  * Class attributes — they are the class's public surface and may be
    read as `Class.attr` from outside the file.
"""

from __future__ import annotations

import ast

from agent_core.models import Finding

__all__ = ["RULE_ID", "RULE_NAME", "SEVERITY", "CONFIDENCE", "check"]

RULE_ID = "RULE007"
RULE_NAME = "unused-variable"
SEVERITY = "low"
CONFIDENCE = 0.80


def _snippet(lines: list[str], lineno: int) -> str:
    if 1 <= lineno <= len(lines):
        return lines[lineno - 1].strip()
    return ""


class _UnusedVariableVisitor(ast.NodeVisitor):
    """Scope-aware pass: collect assignments and loaded names per scope."""

    def __init__(self, file: str, lines: list[str]):
        self.file = file
        self.lines = lines
        self.findings: list[Finding] = []
        self.scopes: list[dict] = []
        self.all_used: set[str] = set()  # union of every scope's loaded names

    def _push(self) -> None:
        self.scopes.append({"assigned": {}, "used": set(), "imports": set()})

    def _pop(self) -> dict:
        scope = self.scopes.pop()
        self.all_used |= scope["used"]
        return scope

    def _report(self, scope: dict, global_used: set | None = None) -> None:
        for name, node in scope["assigned"].items():
            if name.startswith("_"):
                continue
            if name in scope["imports"]:
                continue
            if name in scope["used"]:
                continue
            # Module-level variables may be used inside functions (a
            # different scope); only flag them if unused anywhere.
            if global_used is not None and name in global_used:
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
                    message=f"Variable '{name}' is assigned but never used",
                    snippet=_snippet(self.lines, line),
                    suggested_fix=f"Remove the assignment to '{name}'",
                )
            )

    def visit_Name(self, node: ast.Name) -> None:
        if self.scopes:
            if isinstance(node.ctx, ast.Load):
                self.scopes[-1]["used"].add(node.id)
            elif isinstance(node.ctx, ast.Store):
                self.scopes[-1]["assigned"][node.id] = node
        self.generic_visit(node)

    def visit_Import(self, node: ast.Import) -> None:
        if self.scopes:
            for alias in node.names:
                self.scopes[-1]["imports"].add(
                    (alias.asname or alias.name).split(".")[0]
                )
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if self.scopes:
            for alias in node.names:
                if alias.name != "*":
                    self.scopes[-1]["imports"].add(alias.asname or alias.name)
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        self._push()
        self.generic_visit(node)
        scope = self._pop()
        self._report(scope)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        # Collect so loads inside the class count, but never report the
        # class scope: attributes are public surface (Class.attr).
        self._push()
        self.generic_visit(node)
        self._pop()


def check(tree: ast.AST, filename: str) -> list[Finding]:
    """Run RULE007 over a parsed module; returns unused-variable findings."""
    try:
        with open(filename, encoding="utf-8", errors="ignore") as fh:
            lines = fh.read().splitlines()
    except OSError:
        lines = []

    visitor = _UnusedVariableVisitor(filename, lines)
    visitor._push()
    visitor.visit(tree)
    module_scope = visitor._pop()
    visitor._report(module_scope, global_used=visitor.all_used | module_scope["used"])
    return visitor.findings
