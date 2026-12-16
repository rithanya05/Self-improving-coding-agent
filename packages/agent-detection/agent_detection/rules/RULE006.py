"""agent_detection/rules/RULE006.py — RULE006 shell=True / os.system.

Flags two ways of running a shell command from Python, both
injection-prone when any part of the command comes from input:

  * `os.system(cmd)` — runs the command through the shell.
  * `subprocess.<fn>(cmd, shell=True)` — same, for call, check_call,
    check_output, run, and Popen.

The fix is `subprocess.run([...], check=True)` with the command as a
list and no shell. `shell=False` (or no `shell` keyword at all) is
clean, and `os.popen()` is out of scope for this rule.
"""

from __future__ import annotations

import ast

from agent_core.models import Finding

__all__ = ["RULE_ID", "RULE_NAME", "SEVERITY", "CONFIDENCE", "check"]

RULE_ID = "RULE006"
RULE_NAME = "shell-true"
SEVERITY = "high"
CONFIDENCE = 0.87

_SUBPROCESS_FUNCS = {"call", "check_call", "check_output", "run", "Popen"}


def _snippet(lines: list[str], lineno: int) -> str:
    if 1 <= lineno <= len(lines):
        return lines[lineno - 1].strip()
    return ""


def _shell_true(node: ast.Call) -> bool:
    """True when the call passes shell=<truthy constant>."""
    for kw in node.keywords:
        if kw.arg == "shell" and isinstance(kw.value, ast.Constant):
            return bool(kw.value.value)
    return False


def check(tree: ast.AST, filename: str) -> list[Finding]:
    """Run RULE006 over a parsed module; returns shell-command findings."""
    try:
        with open(filename, encoding="utf-8", errors="ignore") as fh:
            lines = fh.read().splitlines()
    except OSError:
        lines = []

    # Names bound to the os / subprocess modules (aliases included), and
    # subprocess functions imported directly (`from subprocess import run`).
    os_names: set[str] = set()
    subprocess_names: set[str] = set()
    subprocess_funcs: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                bound = alias.asname or alias.name.split(".")[0]
                if alias.name == "os":
                    os_names.add(bound)
                elif alias.name == "subprocess":
                    subprocess_names.add(bound)
        elif isinstance(node, ast.ImportFrom) and node.module == "subprocess":
            for alias in node.names:
                if alias.name in _SUBPROCESS_FUNCS:
                    subprocess_funcs.add(alias.asname or alias.name)

    findings: list[Finding] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        message = fix = None
        if (
            isinstance(func, ast.Attribute)
            and isinstance(func.value, ast.Name)
            and func.value.id in os_names
            and func.attr == "system"
        ):
            message = "os.system() runs a shell command and is injection-prone"
            fix = "Use subprocess.run([...], check=True) without a shell"
        elif (
            isinstance(func, ast.Attribute)
            and isinstance(func.value, ast.Name)
            and func.value.id in subprocess_names
            and func.attr in _SUBPROCESS_FUNCS
            and _shell_true(node)
        ):
            message = "subprocess call with shell=True runs a shell command and is injection-prone"
            fix = "Remove shell=True and pass the command as a list"
        elif (
            isinstance(func, ast.Name)
            and func.id in subprocess_funcs
            and _shell_true(node)
        ):
            message = "subprocess call with shell=True runs a shell command and is injection-prone"
            fix = "Remove shell=True and pass the command as a list"
        if message is None:
            continue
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
