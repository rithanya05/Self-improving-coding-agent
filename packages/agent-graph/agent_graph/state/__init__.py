"""agent_graph/state — shared state for the LangGraph workflow.

One dict flows through every node; each node adds its results and
passes it on. Findings travel as plain dicts (`Finding.to_dict()`),
because LangGraph state must be serialisable — nodes convert them back
with `to_findings()` when they need real `Finding` objects.

Node order (wired up in workflow/):
    ingest -> detect -> retrieve -> triage -> fix -> verify -> act -> learn

Action values are hyphenated (`auto-fix`, `notify`, `log`), matching
agent_action — the reference build's `auto_fix` underscore is
superseded.
"""
from __future__ import annotations

from typing import TypedDict

from agent_core.models import Finding

__all__ = ["GraphState", "to_findings", "NODE_ORDER"]

NODE_ORDER = (
    "ingest",
    "detect",
    "retrieve",
    "triage",
    "fix",
    "verify",
    "act",
    "learn",
)


class GraphState(TypedDict, total=False):
    repo_path: str
    apply_fixes: bool
    work_repo: str          # repo copy that fixes are applied to
    files: list[str]
    findings: list[dict]    # Finding.to_dict() — serialisable for LangGraph
    rag_backend: str
    llm_provider: str
    health: dict
    actions: list[dict]
    fixed_files: list[str]
    # optional caller inputs
    github_repo: str        # "owner/name" for PRs (act node)
    workdir: str            # where logs/audit land (act node)
    db_path: str            # SQLite path (learn node)


def to_findings(state: GraphState) -> list[Finding]:
    """Rebuild Finding objects from the state's finding dicts."""
    out: list[Finding] = []
    for f in state.get("findings", []):
        if isinstance(f, dict):
            out.append(Finding(**{k: v for k, v in f.items()
                                  if k in Finding.__dataclass_fields__}))
        else:
            out.append(f)
    return out
