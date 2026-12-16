"""agent_detection/rules/RULE010.py — RULE010 hardcoded secret.

Flags a string literal of 8+ characters assigned to a secret-named
variable (`password`, `api_key`, `secret`, `token`, ...). Secrets in
source end up in git history forever; the fix is reading them from an
environment variable.

Checked shapes: plain assignment, annotated assignment, attribute
assignment (`self.api_key = ...`), and function default arguments.
Reading from the environment (`os.environ[...]`, `os.getenv(...)`) is
clean — the value is not a literal. Secret words must appear as a whole
name part, so `tokenizer = "bert-base"` is not flagged.
"""

from __future__ import annotations

import ast
import re

from agent_core.models import Finding

__all__ = ["RULE_ID", "RULE_NAME", "SEVERITY", "CONFIDENCE", "check"]

RULE_ID = "RULE010"
RULE_NAME = "hardcoded-secret"
SEVERITY = "critical"
CONFIDENCE = 0.90

_SECRET_NAME = re.compile(
    r"(^|_)(password|passwd|api_key|apikey|secret|token|private_key)(_|$)",
    re.IGNORECASE,
)
_MIN_LENGTH = 8


def _snippet(lines: list[str], lineno: int) -> str:
    if 1 <= lineno <= len(lines):
        return lines[lineno - 1].strip()
    return ""


def _is_secret_value(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and len(node.value) >= _MIN_LENGTH
    )


def _finding(filename: str, lines: list[str], node: ast.AST, name: str) -> Finding:
    return Finding(
        file=filename,
        rule_id=RULE_ID,
        rule_name=RULE_NAME,
        line=node.lineno,
        col=node.col_offset,
        severity=SEVERITY,
        confidence=CONFIDENCE,
        message=f"Hardcoded secret in source code (variable '{name}')",
        snippet=_snippet(lines, node.lineno),
        suggested_fix="Read the secret from an environment variable instead",
    )


def check(tree: ast.AST, filename: str) -> list[Finding]:
    """Run RULE010 over a parsed module; returns hardcoded-secret findings."""
    try:
        with open(filename, encoding="utf-8", errors="ignore") as fh:
            lines = fh.read().splitlines()
    except OSError:
        lines = []

    findings: list[Finding] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and _is_secret_value(node.value):
            for target in node.targets:
                name = None
                if isinstance(target, ast.Name):
                    name = target.id
                elif isinstance(target, ast.Attribute):
                    name = target.attr
                if name and _SECRET_NAME.search(name):
                    findings.append(_finding(filename, lines, node, name))
        elif (
            isinstance(node, ast.AnnAssign)
            and node.value is not None
            and _is_secret_value(node.value)
        ):
            target = node.target
            name = (
                target.id
                if isinstance(target, ast.Name)
                else target.attr
                if isinstance(target, ast.Attribute)
                else None
            )
            if name and _SECRET_NAME.search(name):
                findings.append(_finding(filename, lines, node, name))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            all_args = node.args.posonlyargs + node.args.args
            pairs = list(
                zip(
                    all_args[len(all_args) - len(node.args.defaults) :],
                    node.args.defaults,
                )
            )
            pairs += [
                (arg, default)
                for arg, default in zip(node.args.kwonlyargs, node.args.kw_defaults)
                if default is not None
            ]
            for arg, default in pairs:
                if _SECRET_NAME.search(arg.arg) and _is_secret_value(default):
                    findings.append(_finding(filename, lines, node, arg.arg))
    return findings
