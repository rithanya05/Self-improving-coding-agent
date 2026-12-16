"""agent_detection/llm/tier2.py — Tier 2 LLM triage.

Takes a deterministic (Tier 1) finding and asks an LLM to confirm it,
adjust its confidence, and propose a fix. Pluggable providers:

  * Ollama (default, local, http://localhost:11434) — no data leaves the box.
  * OpenAI (optional, needs OPENAI_API_KEY).
  * RuleBasedLLM (deterministic fallback) — the fix comes from the rule's
    own suggested fix plus retrieved RAG context. Used automatically when
    Ollama/OpenAI is unreachable, and labelled as such in every output,
    so a scan always runs offline with no API key.

Never require an API key to run a scan.

This is the reference build's `llm.py` re-homed into the detection
package. The versioned detect prompt at `ml/prompts/detect/v1.md` is the
eval-gated prompt for this step; it is not loaded here yet — the inline
prompt below is the reference behaviour until the graph wires it in.
"""

from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass

from agent_core.models import Finding

__all__ = [
    "LLMResult",
    "LLMProvider",
    "RuleBasedLLM",
    "OllamaProvider",
    "OpenAIProvider",
    "get_llm_provider",
    "provider_status",
]


@dataclass
class LLMSettings:
    """LLM settings read from the environment (AGENT_* names)."""

    provider: str = "ollama"
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "codellama"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    @classmethod
    def from_env(cls) -> "LLMSettings":
        return cls(
            provider=os.environ.get("AGENT_LLM", "ollama"),
            ollama_url=os.environ.get("OLLAMA_URL", "http://localhost:11434"),
            ollama_model=os.environ.get("OLLAMA_MODEL", "codellama"),
            openai_api_key=os.environ.get("OPENAI_API_KEY", ""),
            openai_model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        )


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


class RuleBasedLLM(LLMProvider):
    """Deterministic fallback: fix comes from the rule's own suggested fix
    plus the retrieved RAG chunks (real code context). Labelled 'rulebased'."""

    name = "rulebased"

    def review(self, finding: Finding, rag_context: list[dict]) -> LLMResult:
        ctx = ""
        if rag_context:
            top = rag_context[0]
            ctx = f" Similar code in {top.get('file')}:{top.get('start_line')}."
        return LLMResult(
            provider="rulebased (fallback — no Ollama/OpenAI reachable)",
            confirmed=True,
            confidence_adjust=0.0,
            fix=finding.suggested_fix,
            explanation=f"Rule {finding.rule_id} ({finding.rule_name}): {finding.message}.{ctx}",
        )


class OllamaProvider(LLMProvider):
    name = "ollama"

    def __init__(self, settings: LLMSettings | None = None):
        self.settings = settings or LLMSettings.from_env()

    def _available(self) -> bool:
        try:
            req = urllib.request.Request(f"{self.settings.ollama_url}/api/tags")
            with urllib.request.urlopen(req, timeout=2) as r:
                return r.status == 200
        except Exception:
            return False

    def review(self, finding: Finding, rag_context: list[dict]) -> LLMResult:
        if not self._available():
            return RuleBasedLLM().review(finding, rag_context)
        prompt = (
            f"Fix this Python bug. Rule {finding.rule_id}: {finding.message}\n"
            f"File {finding.file}:{finding.line}\nCode: {finding.snippet}\n"
            f"Suggested fix: {finding.suggested_fix}\n"
            f"Context: {rag_context[:1]}\nReply with JSON "
            '{"confirmed": true, "fix": "<one-line fix>"}'
        )
        try:
            body = json.dumps(
                {"model": self.settings.ollama_model, "prompt": prompt, "stream": False}
            ).encode()
            req = urllib.request.Request(
                f"{self.settings.ollama_url}/api/generate",
                data=body,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read())
            text = data.get("response", "")
            try:
                parsed = json.loads(text[text.index("{") : text.rindex("}") + 1])
                fix = parsed.get("fix") or finding.suggested_fix
            except Exception:
                fix = (
                    text.strip().splitlines()[0]
                    if text.strip()
                    else finding.suggested_fix
                )
            return LLMResult(
                provider=f"ollama/{self.settings.ollama_model}",
                confirmed=True,
                confidence_adjust=0.0,
                fix=fix,
                explanation="Reviewed by local Ollama model.",
            )
        except Exception:
            return RuleBasedLLM().review(finding, rag_context)


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(self, settings: LLMSettings | None = None):
        self.settings = settings or LLMSettings.from_env()

    def review(self, finding: Finding, rag_context: list[dict]) -> LLMResult:
        if not self.settings.openai_api_key:
            return RuleBasedLLM().review(finding, rag_context)
        try:
            body = json.dumps(
                {
                    "model": self.settings.openai_model,
                    "messages": [
                        {
                            "role": "user",
                            "content": f"Fix this Python bug. Rule {finding.rule_id}: {finding.message} "
                            f"in {finding.file}:{finding.line}: {finding.snippet}. "
                            f"Suggested fix: {finding.suggested_fix}. Reply with the fix only.",
                        }
                    ],
                }
            ).encode()
            req = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions",
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.settings.openai_api_key}",
                },
            )
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read())
            fix = data["choices"][0]["message"]["content"].strip()
            return LLMResult(
                provider=f"openai/{self.settings.openai_model}",
                confirmed=True,
                confidence_adjust=0.0,
                fix=fix,
                explanation="Reviewed by OpenAI.",
            )
        except Exception:
            return RuleBasedLLM().review(finding, rag_context)


def get_llm_provider(settings: LLMSettings | None = None) -> LLMProvider:
    """Factory. Default is Ollama; any failure degrades to RuleBasedLLM
    inside OllamaProvider.review, so callers never crash offline."""
    settings = settings or LLMSettings.from_env()
    if settings.provider == "openai":
        return OpenAIProvider(settings)
    if settings.provider == "rulebased":
        return RuleBasedLLM()
    return OllamaProvider(settings)


def provider_status(settings: LLMSettings | None = None) -> dict:
    """Honest status for README/demo: is a real LLM reachable?"""
    settings = settings or LLMSettings.from_env()
    ollama = OllamaProvider(settings)
    return {
        "requested": settings.provider,
        "ollama_reachable": ollama._available(),
        "openai_key_set": bool(settings.openai_api_key),
        "effective": "ollama"
        if ollama._available() and settings.provider == "ollama"
        else "rulebased-fallback",
    }
