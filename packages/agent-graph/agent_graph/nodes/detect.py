"""agent_graph/nodes/detect.py — the detect node.

Second node in the graph: deterministic detection over the files
ingest collected. Two tiers, no LLM yet:

  * AST rules (agent_detection registry) — the guaranteed tier.
  * Ruff (agent_detection.ruff) — best-effort; returns nothing when
    the ruff binary is not installed.

AST findings come first, so when both tiers report the same
(file, rule, line) the dedup keeps the AST version, which carries the
richer message and suggested fix. A file that does not parse is
reported as a RULE000 syntax-error finding rather than skipped — it
is the most broken file in the repo, not a reason to crash the scan.

Findings go into the state as plain dicts (serialisable for
LangGraph checkpointing); later nodes rebuild Finding objects with
state.to_findings(). Action assignment is triage's job, not this
node's.
"""

from __future__ import annotations

import ast
from pathlib import Path

from agent_core.models import Finding
from agent_detection import all_rules
from agent_detection.dedup import dedup
from agent_detection.ruff import run_ruff

from ..state import GraphState
from .ingest import collect_py_files

__all__ = ["detect", "detect_file"]


def detect_file(path: str | Path) -> list[Finding]:
    """Run every registered AST rule on one file."""
    path = Path(path)
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        lines = source.splitlines()
        lineno = e.lineno or 1
        snippet = lines[lineno - 1].strip() if 1 <= lineno <= len(lines) else ""
        return [
            Finding(
                rule_id="RULE000",
                rule_name="syntax-error",
                file=str(path),
                line=lineno,
                severity="critical",
                confidence=0.99,
                message=f"SyntaxError: {e.msg}",
                snippet=snippet,
                suggested_fix="Fix the syntax error reported by Python",
            )
        ]
    findings: list[Finding] = []
    for rule in all_rules():
        findings.extend(rule.check(tree, str(path)))
    return findings


def detect(state: GraphState) -> GraphState:
    """LangGraph node: populate findings in the state."""
    files = state.get("files") or [str(p) for p in collect_py_files(state["repo_path"])]
    findings: list[Finding] = []
    for path in files:
        findings.extend(detect_file(path))
    findings.extend(run_ruff(files))
    findings = dedup(findings)
    return {"findings": [f.to_dict() for f in findings]}
