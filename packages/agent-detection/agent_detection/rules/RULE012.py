"""agent_detection/rules/RULE012.py — RULE012 broad except.

Flags `except Exception:` — it catches nearly everything, so real bugs
(a typo'd name, a failed import inside the try) get silently swallowed
along with the error you meant to handle. The fix is catching the
specific exception type, or at least logging what was caught.

`except BaseException:` is flagged too — it is broader still, catching
KeyboardInterrupt and SystemExit. A bare `except:` is RULE003's job,
not this rule's.
"""

from __future__ import annotations

import ast

from agent_core.models import Finding

__all__ = ["RULE_ID", "RULE_NAME", "SEVERITY", "CONFIDENCE", "check"]

RULE_ID = "RULE012"
RULE_NAME = "broad-except"
SEVERITY = "medium"
CONFIDENCE = 0.70

_BROAD = {"Exception", "BaseException"}


def _snippet(lines: list[str], lineno: int) -> str:
    if 1 <= lineno <= len(lines):
        return lines[lineno - 1].strip()
    return ""


def _is_broad(exc_type: ast.AST | None) -> bool:
    if exc_type is None:
        return False  # bare except: — RULE003
    if isinstance(exc_type, ast.Tuple):
        return any(_is_broad(elt) for elt in exc_type.elts)
    return isinstance(exc_type, ast.Name) and exc_type.id in _BROAD


def check(tree: ast.AST, filename: str) -> list[Finding]:
    """Run RULE012 over a parsed module; returns broad-except findings."""
    try:
        with open(filename, encoding="utf-8", errors="ignore") as fh:
            lines = fh.read().splitlines()
    except OSError:
        lines = []

    findings: list[Finding] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ExceptHandler):
            continue
        if not _is_broad(node.type):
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
                message="'except Exception:' is too broad and may hide real bugs",
                snippet=_snippet(lines, node.lineno),
                suggested_fix="Catch the specific exception type, or log the error",
            )
        )
    return findings
