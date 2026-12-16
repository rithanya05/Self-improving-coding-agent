"""agent_llm/providers/vllm.py — self-hosted vLLM provider.

vLLM serves an OpenAI-compatible API, so this is the same chat
completions shape as the OpenAI provider, pointed at your own
server — GPU inference with no data leaving your infrastructure and
no per-token bill. No API key is required (vLLM accepts any bearer
token unless started with --api-key).

If no model is configured, the first model the server reports from
/v1/models is used. When the server is unreachable the review
degrades to the rule-based fallback, labelled as such.
"""

from __future__ import annotations

import json
import urllib.request

from agent_core.models import Finding

from . import LLMProvider, LLMResult, build_prompt, parse_fix

__all__ = ["VLLMProvider"]


class VLLMProvider(LLMProvider):
    name = "vllm"

    def __init__(
        self, url: str = "http://localhost:8000", model: str = "", api_key: str = ""
    ):
        self.url = url.rstrip("/")
        self.model = model
        self.api_key = api_key

    def _served_models(self) -> list[str]:
        try:
            req = urllib.request.Request(f"{self.url}/v1/models")
            with urllib.request.urlopen(req, timeout=2) as r:
                data = json.loads(r.read())
            return [m["id"] for m in data.get("data", [])]
        except Exception:
            return []

    def available(self) -> bool:
        return bool(self._served_models())

    def review(self, finding: Finding, rag_context: list[dict]) -> LLMResult:
        model = self.model
        if not model:
            served = self._served_models()
            model = served[0] if served else ""
        if not model:
            from ..fallback import RuleBasedLLM

            return RuleBasedLLM().review(finding, rag_context)
        try:
            body = json.dumps(
                {
                    "model": model,
                    "messages": [
                        {"role": "user", "content": build_prompt(finding, rag_context)}
                    ],
                }
            ).encode()
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            req = urllib.request.Request(
                f"{self.url}/v1/chat/completions", data=body, headers=headers
            )
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read())
            text = data["choices"][0]["message"]["content"]
            return LLMResult(
                provider=f"vllm/{model}",
                confirmed=True,
                confidence_adjust=0.0,
                fix=parse_fix(text, finding),
                explanation="Reviewed by self-hosted vLLM model.",
            )
        except Exception:
            from ..fallback import RuleBasedLLM

            return RuleBasedLLM().review(finding, rag_context)
