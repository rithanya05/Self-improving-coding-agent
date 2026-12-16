"""agent_detection/rules/RULE004.py — RULE004 unused import.

Flags an imported name that is never used anywhere in the file.
Bound name follows the import form: `import os.path` binds `os`,
`import numpy as np` binds `np`, `from x import y as z` binds `z`.
`from x import *` is skipped — its names cannot be known statically.

Scope rule (same module-scope fix as RULE001): a module-level import
counts as used if the name is loaded anywhere in the file, including
inside functions. A function-local import is judged only against the
names loaded in that function.

One deliberate improvement over the reference build: a name listed in
`__all__` counts as used — re-exported imports are not unused.
"""

from __future__ import annotations

import ast

from agent_core.models import Finding

__all__ = ["RULE_ID", "RULE_NAME", "SEVERITY", "CONFIDENCE", "check"]

RULE_ID = "RULE004"
RULE_NAME = "unused-import"
SEVERITY = "low"
CONFIDENCE = 0.95


def _snippet(lines: list[str], lineno: int) -> str:
    if 1 <= lineno <= len(lines):
        return lines[lineno - 1].strip()
    return ""


class _UnusedImportVisitor(ast.NodeVisitor):
    """Scope-aware pass: collect imports and loaded names per scope."""

    def __init__(self, file: str, lines: list[str]):
        self.file = file
        self.lines = lines
        self.findings: list[Finding] = []
        self.scopes: list[dict] = []
        self.all_used: set[str] = set()  # union of every scope's loaded names

    def _push(self) -> None:
        self.scopes.append({"imports": {}, "used": set()})

    def _pop(self) -> dict:
        scope = self.scopes.pop()
        self.all_used |= scope["used"]
        return scope

    def _use(self, name: str) -> None:
        if self.scopes:
            self.scopes[-1]["used"].add(name)

    def _import(self, name: str, node: ast.AST) -> None:
        if self.scopes:
            self.scopes[-1]["imports"][name] = node

    def _report(self, scope: dict, global_used: set | None = None) -> None:
        for name, node in scope["imports"].items():
            if name in scope["used"]:
                continue
            # Module-level imports may be used inside functions (a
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
                    message=f"Imported name '{name}' is never used",
                    snippet=_snippet(self.lines, line),
                    suggested_fix=f"Remove the import of '{name}'",
                )
            )

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, ast.Load):
            self._use(node.id)
        self.generic_visit(node)

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            name = (alias.asname or alias.name).split(".")[0]
            self._import(name, node)
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            if alias.name == "*":
                continue
            self._import(alias.asname or alias.name, node)
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        self._push()
        self.generic_visit(node)
        scope = self._pop()
        self._report(scope)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._push()
        self.generic_visit(node)
        scope = self._pop()
        self._report(scope)


def check(tree: ast.AST, filename: str) -> list[Finding]:
    """Run RULE004 over a parsed module; returns unused-import findings."""
    try:
        with open(filename, encoding="utf-8", errors="ignore") as fh:
            lines = fh.read().splitlines()
    except OSError:
        lines = []

    visitor = _UnusedImportVisitor(filename, lines)
    visitor._push()
    visitor.visit(tree)
    module_scope = visitor._pop()

    # Names listed in __all__ count as used (re-exports).
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets)
            and isinstance(node.value, (ast.List, ast.Tuple))
        ):
            for elt in node.value.elts:
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                    module_scope["used"].add(elt.value)

    visitor._report(module_scope, global_used=visitor.all_used | module_scope["used"])
    return visitor.findings
