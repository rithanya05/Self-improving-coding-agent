"""agent_detection/rules/RULE003.py — RULE003 bare except.

Flags a bare `except:` — it catches everything, including
KeyboardInterrupt and SystemExit, so real bugs and Ctrl-C get swallowed
silently. The fix is `except Exception:`.

Only a bare `except:` is flagged. `except Exception:` is a different
rule (broad except, not one of the six core rules), and specific
exception types are clean.
"""

from __future__ import annotations

import ast

from agent_core.models import Finding

__all__ = ["RULE_ID", "RULE_NAME", "SEVERITY", "CONFIDENCE", "check"]

RULE_ID = "RULE003"
RULE_NAME = "bare-except"
SEVERITY = "medium"
CONFIDENCE = 0.90


def _snippet(lines: list[str], lineno: int) -> str:
    if 1 <= lineno <= len(lines):
        return lines[lineno - 1].strip()
    return ""


def check(tree: ast.AST, filename: str) -> list[Finding]:
    """Run RULE003 over a parsed module; returns bare-except findings."""
    try:
        with open(filename, encoding="utf-8", errors="ignore") as fh:
            lines = fh.read().splitlines()
    except OSError:
        lines = []

    findings: list[Finding] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ExceptHandler):
            continue
        if node.type is not None:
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
                message="Bare 'except:' catches everything, including KeyboardInterrupt",
                snippet=_snippet(lines, node.lineno),
                suggested_fix="Change 'except:' to 'except Exception:'",
            )
        )
    return findings
