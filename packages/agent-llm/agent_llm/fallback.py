"""agent_llm/fallback.py — the deterministic rule-based fallback.

Used automatically when no LLM backend is reachable, and labelled as
such in every output: the fix comes from the rule's own suggested fix
plus the retrieved RAG context. This is what guarantees a scan always
runs offline with no API key — and what makes the demo numbers honest,
since they were produced by this fallback, not a real model.
"""

from __future__ import annotations

from agent_core.models import Finding

from .providers import LLMProvider, LLMResult

__all__ = ["RuleBasedLLM"]


class RuleBasedLLM(LLMProvider):
    name = "rulebased"

    def review(self, finding: Finding, rag_context: list[dict]) -> LLMResult:
        ctx = ""
        if rag_context:
            top = rag_context[0]
            ctx = f" Similar code in {top.get('file')}:{top.get('start_line')}."
        return LLMResult(
            provider="rulebased (fallback — no LLM backend reachable)",
            confirmed=True,
            confidence_adjust=0.0,
            fix=finding.suggested_fix,
            explanation=(
                f"Rule {finding.rule_id} ({finding.rule_name}): {finding.message}.{ctx}"
            ),
        )
