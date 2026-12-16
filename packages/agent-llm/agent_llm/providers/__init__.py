"""agent_llm/providers — pluggable LLM providers for Tier 2 triage.

Every provider reviews a deterministic finding and returns an
LLMResult: confirmed or not, a confidence adjustment, a fix, and an
explanation. Providers never raise and never require an API key to
run a scan: when the backend is unreachable they degrade to the
rule-based fallback (agent_llm.fallback), labelled as such in every
result.

  * OllamaProvider — local, default. No data leaves the box.
  * OpenAIProvider — optional, needs an API key.
  * VLLMProvider — self-hosted vLLM server (OpenAI-compatible API).

The shared types live here, above the provider imports, so provider
modules can import them from the package without a cycle.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from agent_core.models import Finding

__all__ = [
    "LLMResult",
    "LLMProvider",
    "build_prompt",
    "parse_fix",
    "OllamaProvider",
    "OpenAIProvider",
    "VLLMProvider",
]


@dataclass
class LLMResult:
    provider: str
    confirmed: bool
    confidence_adjust: float  # delta applied to base confidence, e.g. -0.05..+0.05
    fix: str
    explanation: str


class LLMProvider:
    name = "base"

    def review(self, finding: Finding, rag_context: list[dict]) -> LLMResult:
        raise NotImplementedError

    def available(self) -> bool:
        """Whether the backend is reachable right now."""
        return True


def build_prompt(finding: Finding, rag_context: list[dict]) -> str:
    return (
        f"Fix this Python bug. Rule {finding.rule_id}: {finding.message}\n"
        f"File {finding.file}:{finding.line}\nCode: {finding.snippet}\n"
        f"Suggested fix: {finding.suggested_fix}\n"
        f"Context: {rag_context[:1]}\nReply with JSON "
        '{"confirmed": true, "fix": "<one-line fix>"}'
    )


def parse_fix(text: str, finding: Finding) -> str:
    """Extract the fix from a model reply: JSON if present, else the
    first line, else the rule's own suggested fix."""
    try:
        parsed = json.loads(text[text.index("{") : text.rindex("}") + 1])
        return parsed.get("fix") or finding.suggested_fix
    except Exception:
        return text.strip().splitlines()[0] if text.strip() else finding.suggested_fix


from .ollama import OllamaProvider  # noqa: E402
from .openai import OpenAIProvider  # noqa: E402
from .vllm import VLLMProvider  # noqa: E402
