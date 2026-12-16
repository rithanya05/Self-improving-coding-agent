"""agent_graph/nodes/triage.py — the triage node.

Fourth node in the graph, and the first place an LLM appears:
deterministic detection already happened, so the model only reviews
findings — it never invents them. For each finding the Tier 2
provider (Ollama by default, OpenAI optional, rule-based fallback
when neither is reachable) confirms or questions it, may sharpen the
suggested fix, and adjusts confidence. The adjusted confidence is
then routed by the calibrated thresholds:

    >= 0.85  auto-fix      0.60-0.84  notify      < 0.60  log

Action values are hyphenated ("auto-fix"), matching agent_action —
the reference build's "auto_fix" underscore is superseded. The
proof-of-exploit gate still applies later: an auto-fix action here
only becomes a PR if the fix verifies.

Set AGENT_ENABLE_LLM=0 to skip the review entirely; actions are then
routed on raw rule confidence and the provider is reported as
"disabled".
"""

from __future__ import annotations

from agent_action.calibration import action_for
from agent_core.feature_flags import FLAGS
from agent_detection.llm import get_llm_provider, provider_status

from ..state import GraphState, to_findings

__all__ = ["triage"]


def triage(state: GraphState) -> GraphState:
    """LangGraph node: LLM-review findings and assign actions."""
    findings = to_findings(state)

    if not FLAGS.llm:
        for f in findings:
            f.llm_provider = "disabled"
            f.action = action_for(f.confidence)
        return {"findings": [f.to_dict() for f in findings], "llm_provider": "disabled"}

    provider = get_llm_provider()
    for f in findings:
        result = provider.review(f, f.rag_context)
        f.llm_provider = result.provider
        if result.fix:
            f.suggested_fix = result.fix
        f.confidence = round(
            max(0.0, min(1.0, f.confidence + result.confidence_adjust)), 3
        )
        f.action = action_for(f.confidence)

    return {
        "findings": [f.to_dict() for f in findings],
        "llm_provider": provider_status().get("effective", provider.name),
    }
