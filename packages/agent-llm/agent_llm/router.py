"""agent_llm/router.py — pick the provider, report honestly, time it.

The router is the package's front door: settings come from the
environment, get_llm_provider() builds the configured backend, and
review() runs one triage review through it while recording latency.

Routing rule: the configured provider is used as-is — every provider
already degrades to the labelled rule-based fallback when its backend
is unreachable, so the router never has to guess. provider_status()
reports what was requested vs what is actually reachable, so the
README and dashboard never claim a real model ran when it didn't.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

from agent_core.models import Finding

from .fallback import RuleBasedLLM
from .latency_tracker import LATENCY
from .providers import (
    LLMProvider,
    LLMResult,
    OllamaProvider,
    OpenAIProvider,
    VLLMProvider,
)

__all__ = ["LLMSettings", "get_llm_provider", "provider_status", "review"]


@dataclass
class LLMSettings:
    """LLM settings read from the environment (AGENT_* names)."""

    provider: str = "ollama"  # ollama | openai | vllm | rulebased
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "codellama"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    vllm_url: str = "http://localhost:8000"
    vllm_model: str = ""  # empty = first model the server reports
    vllm_api_key: str = ""

    @classmethod
    def from_env(cls) -> "LLMSettings":
        return cls(
            provider=os.environ.get("AGENT_LLM", "ollama"),
            ollama_url=os.environ.get("OLLAMA_URL", "http://localhost:11434"),
            ollama_model=os.environ.get("OLLAMA_MODEL", "codellama"),
            openai_api_key=os.environ.get("OPENAI_API_KEY", ""),
            openai_model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
            vllm_url=os.environ.get("VLLM_URL", "http://localhost:8000"),
            vllm_model=os.environ.get("VLLM_MODEL", ""),
            vllm_api_key=os.environ.get("VLLM_API_KEY", ""),
        )


def get_llm_provider(settings: LLMSettings | None = None) -> LLMProvider:
    """Factory. Default is Ollama; any failure degrades to the
    rule-based fallback inside the provider, so callers never crash
    offline and never need an API key."""
    settings = settings or LLMSettings.from_env()
    if settings.provider == "openai":
        return OpenAIProvider(api_key=settings.openai_api_key,
                              model=settings.openai_model)
    if settings.provider == "vllm":
        return VLLMProvider(url=settings.vllm_url,
                            model=settings.vllm_model,
                            api_key=settings.vllm_api_key)
    if settings.provider == "rulebased":
        return RuleBasedLLM()
    return OllamaProvider(url=settings.ollama_url,
                          model=settings.ollama_model)


def provider_status(settings: LLMSettings | None = None) -> dict:
    """Honest status for README/demo: is a real LLM reachable?"""
    settings = settings or LLMSettings.from_env()
    ollama = OllamaProvider(url=settings.ollama_url, model=settings.ollama_model)
    vllm = VLLMProvider(url=settings.vllm_url, model=settings.vllm_model)
    reachable = {
        "ollama": ollama.available(),
        "openai": bool(settings.openai_api_key),
        "vllm": vllm.available(),
        "rulebased": True,
    }
    requested = settings.provider
    effective = requested if reachable.get(requested) else "rulebased-fallback"
    return {"requested": requested, "reachable": reachable,
            "effective": effective}


def review(finding: Finding, rag_context: list[dict],
           settings: LLMSettings | None = None) -> LLMResult:
    """Route one finding to the configured provider, timed."""
    provider = get_llm_provider(settings)
    with LATENCY.timed(provider.name):
        return provider.review(finding, rag_context)
