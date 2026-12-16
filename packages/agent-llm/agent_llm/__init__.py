"""agent_llm — pluggable LLM providers for Tier 2 triage.

`from agent_llm import review, provider_status` is the entry point:
review() routes a finding to the configured backend (Ollama by
default), timed and cost-tracked, degrading to the labelled
rule-based fallback when no backend is reachable.
"""

from .cost_tracker import COST, CostTracker
from .fallback import RuleBasedLLM
from .latency_tracker import LATENCY, LatencyTracker
from .providers import (
    LLMProvider,
    LLMResult,
    OllamaProvider,
    OpenAIProvider,
    VLLMProvider,
)
from .router import LLMSettings, get_llm_provider, provider_status, review

__all__ = [
    "review",
    "provider_status",
    "get_llm_provider",
    "LLMSettings",
    "LLMResult",
    "LLMProvider",
    "OllamaProvider",
    "OpenAIProvider",
    "VLLMProvider",
    "RuleBasedLLM",
    "LATENCY",
    "LatencyTracker",
    "COST",
    "CostTracker",
]
