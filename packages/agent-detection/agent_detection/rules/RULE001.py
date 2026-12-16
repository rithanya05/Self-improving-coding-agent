"""agent_detection/rules/RULE001.py — RULE001 undefined name.

Tier 1 deterministic rule: a name is loaded but never defined anywhere
visible to the place that uses it. Defined means: assigned, a function
or class name, an import, a function argument, or a builtin.

Two scope rules, both from the reference build:
- Module-level definitions are visible inside functions. This is the
  fix for the module-scope false positive found during reference-build
  verification: a global used in a function is not undefined.
- A function's decorators, defaults, and annotations run in the
  enclosing scope, not the function's own scope.

Known trade-off, same as the reference build: a name assigned only
inside one function counts as visible everywhere, so a cross-function
leak (assigned in a(), used in b()) is missed. No false positives on
globals, at the cost of that one miss.
"""

from __future__ import annotations

import ast
import builtins
import difflib
from pathlib import Path

from agent_core.models import Finding

RULE_ID = "RULE001"
RULE_NAME = "undefined-name"
SEVERITY = "high"
CONFIDENCE = 0.93

BUILTINS = set(dir(builtins))


def _snippet(lines: list[str], lineno: int) -> str:
    if 1 <= lineno <= len(lines):
        return lines[lineno - 1].strip()
    return ""


def _module_defined(tree: ast.AST) -> set[str]:
    """Every name defined at module level: assignments, defs, imports."""
    defined = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            defined.add(node.id)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defined.add(node.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                defined.add((alias.asname or alias.name).split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name != "*":
                    defined.add(alias.asname or alias.name)
    return defined


class _UndefinedNameVisitor(ast.NodeVisitor):
    """One AST pass: track defined names per scope, flag loads of the rest."""

    def __init__(self, filename: str, lines: list[str], module_defined: set[str]):
        self.filename = filename
        self.lines = lines
        self.module_defined = module_defined
        self.findings: list[Finding] = []
        self.scopes: list[set[str]] = []

    def _visible(self) -> set[str]:
        visible = set()
        for scope in self.scopes:
            visible |= scope
        return visible | self.module_defined

    def _report(self, node: ast.Name) -> None:
        if node.id in BUILTINS or node.id in self._visible():
            return
        suggestion = difflib.get_close_matches(node.id, sorted(self._visible()), n=1)
        self.findings.append(
            Finding(
                rule_id=RULE_ID,
                rule_name=RULE_NAME,
                file=self.filename,
                line=node.lineno,
                col=node.col_offset,
                severity=SEVERITY,
                confidence=CONFIDENCE,
                message=f"Name '{node.id}' is used but never defined in this scope",
                snippet=_snippet(self.lines, node.lineno),
                suggested_fix=f"Replace '{node.id}' with the closest defined "
                f"name '{suggestion[0] if suggestion else node.id}'",
            )
        )

    def _arg_names(self, node) -> set[str]:
        names = {a.arg for a in node.args.args + node.args.kwonlyargs}
        if node.args.vararg:
            names.add(node.args.vararg.arg)
        if node.args.kwarg:
            names.add(node.args.kwarg.arg)
        return names

    def visit_Module(self, node: ast.Module) -> None:
        self.scopes.append(set())
        self.generic_visit(node)
        self.scopes.pop()

    def visit_FunctionDef(self, node) -> None:
        # Decorators, defaults, and annotations run in the enclosing scope.
        for decorator in node.decorator_list:
            self.visit(decorator)
        for default in node.args.defaults + node.args.kw_defaults:
            if default is not None:
                self.visit(default)
        if node.returns:
            self.visit(node.returns)
        self.scopes[-1].add(node.name)
        self.scopes.append(self._arg_names(node))
        for stmt in node.body:
            self.visit(stmt)
        self.scopes.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        for decorator in node.decorator_list:
            self.visit(decorator)
        for base in node.bases:
            self.visit(base)
        for keyword in node.keywords:
            self.visit(keyword)
        self.scopes[-1].add(node.name)
        self.scopes.append(set())
        for stmt in node.body:
            self.visit(stmt)
        self.scopes.pop()

    def visit_Lambda(self, node: ast.Lambda) -> None:
        for default in node.args.defaults + node.args.kw_defaults:
            if default is not None:
                self.visit(default)
        self.scopes.append(self._arg_names(node))
        self.visit(node.body)
        self.scopes.pop()

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self.scopes[-1].add((alias.asname or alias.name).split(".")[0])
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            if alias.name != "*":
                self.scopes[-1].add(alias.asname or alias.name)
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, ast.Store):
            self.scopes[-1].add(node.id)
        elif isinstance(node.ctx, ast.Load):
            self._report(node)
        self.generic_visit(node)


def check(tree: ast.AST, filename: str) -> list[Finding]:
    """Run RULE001 on a parsed module. Returns findings (may be empty)."""
    try:
        lines = (
            Path(filename).read_text(encoding="utf-8", errors="replace").splitlines()
        )
    except OSError:
        lines = []
    visitor = _UndefinedNameVisitor(str(filename), lines, _module_defined(tree))
    visitor.visit(tree)
    return visitor.findings
