"""agent_llm/providers/openai.py — OpenAI provider (optional).

Needs an API key; without one — or on any request failure — the
review degrades to the rule-based fallback, labelled as such. A
scan never requires a key and never crashes on the network.
"""

from __future__ import annotations

import json
import urllib.request

from agent_core.models import Finding

from . import LLMProvider, LLMResult, build_prompt, parse_fix

__all__ = ["OpenAIProvider"]


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(
        self,
        api_key: str = "",
        model: str = "gpt-4o-mini",
        base_url: str = "https://api.openai.com/v1",
    ):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    def available(self) -> bool:
        return bool(self.api_key)

    def review(self, finding: Finding, rag_context: list[dict]) -> LLMResult:
        if not self.api_key:
            from ..fallback import RuleBasedLLM

            return RuleBasedLLM().review(finding, rag_context)
        try:
            body = json.dumps(
                {
                    "model": self.model,
                    "messages": [
                        {"role": "user", "content": build_prompt(finding, rag_context)}
                    ],
                }
            ).encode()
            req = urllib.request.Request(
                f"{self.base_url}/chat/completions",
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}",
                },
            )
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read())
            text = data["choices"][0]["message"]["content"]
            return LLMResult(
                provider=f"openai/{self.model}",
                confirmed=True,
                confidence_adjust=0.0,
                fix=parse_fix(text, finding),
                explanation="Reviewed by OpenAI.",
            )
        except Exception:
            from ..fallback import RuleBasedLLM

            return RuleBasedLLM().review(finding, rag_context)
