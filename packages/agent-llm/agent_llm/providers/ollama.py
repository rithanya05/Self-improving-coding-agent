"""agent_llm/providers/ollama.py — local Ollama provider (the default).

No data leaves the box: the model runs on localhost. When Ollama is
not reachable the review degrades to the rule-based fallback,
labelled as such — a scan always runs offline with no API key.
"""

from __future__ import annotations

import json
import urllib.request

from agent_core.models import Finding

from . import LLMProvider, LLMResult, build_prompt, parse_fix

__all__ = ["OllamaProvider"]


class OllamaProvider(LLMProvider):
    name = "ollama"

    def __init__(self, url: str = "http://localhost:11434", model: str = "codellama"):
        self.url = url.rstrip("/")
        self.model = model

    def available(self) -> bool:
        try:
            req = urllib.request.Request(f"{self.url}/api/tags")
            with urllib.request.urlopen(req, timeout=2) as r:
                return r.status == 200
        except Exception:
            return False

    def review(self, finding: Finding, rag_context: list[dict]) -> LLMResult:
        if not self.available():
            from ..fallback import RuleBasedLLM

            return RuleBasedLLM().review(finding, rag_context)
        try:
            body = json.dumps(
                {
                    "model": self.model,
                    "prompt": build_prompt(finding, rag_context),
                    "stream": False,
                }
            ).encode()
            req = urllib.request.Request(
                f"{self.url}/api/generate",
                data=body,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read())
            return LLMResult(
                provider=f"ollama/{self.model}",
                confirmed=True,
                confidence_adjust=0.0,
                fix=parse_fix(data.get("response", ""), finding),
                explanation="Reviewed by local Ollama model.",
            )
        except Exception:
            from ..fallback import RuleBasedLLM

            return RuleBasedLLM().review(finding, rag_context)
