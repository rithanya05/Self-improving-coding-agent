"""agent_llm/cost_tracker.py — what did the LLM calls cost?

Tracks token usage and dollar cost per provider/model. Local
backends (Ollama, vLLM, rule-based) cost exactly $0 per token —
that is the point of self-hosting — so in the default setup this
tracker proves the bill is zero, and only starts counting if you
route to a paid API.

Feeds the observability metric agent_llm_cost_dollars_total and the
dashboard's "LLM cost" panel. In-memory and process-wide, like the
latency tracker; Prometheus is where costs persist.

Prices are USD per 1M tokens (input, output) and they change —
treat PRICING as editable config and check your provider's current
rates before trusting a total for billing.
"""

from __future__ import annotations

import threading

__all__ = ["PRICING", "CostTracker", "COST", "estimate_tokens"]

PRICING: dict[str, tuple[float, float]] = {
    # model: (input $/1M tokens, output $/1M tokens)
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
    # local models are free per token — listed so lookups never miss
    "codellama": (0.0, 0.0),
}


def estimate_tokens(text: str) -> int:
    """Rough token estimate (~4 characters per token) for backends
    that don't report usage. Labelled an estimate wherever used."""
    return max(1, len(text) // 4)


class CostTracker:
    def __init__(self):
        self._rows: dict[tuple[str, str], dict] = {}
        self._lock = threading.Lock()

    def record(
        self, provider: str, model: str, input_tokens: int, output_tokens: int
    ) -> float:
        """Record one call; returns its cost in USD."""
        in_price, out_price = PRICING.get(model, (0.0, 0.0))
        cost = (input_tokens * in_price + output_tokens * out_price) / 1_000_000
        with self._lock:
            row = self._rows.setdefault(
                (provider, model),
                {
                    "provider": provider,
                    "model": model,
                    "calls": 0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "cost_usd": 0.0,
                },
            )
            row["calls"] += 1
            row["input_tokens"] += input_tokens
            row["output_tokens"] += output_tokens
            row["cost_usd"] += cost
        return cost

    def total(self, provider: str | None = None) -> float:
        """Total USD spent, optionally for one provider."""
        with self._lock:
            return sum(
                r["cost_usd"]
                for r in self._rows.values()
                if provider is None or r["provider"] == provider
            )

    def summary(self) -> list[dict]:
        """Per provider/model usage, most expensive first."""
        with self._lock:
            rows = [
                dict(r, cost_usd=round(r["cost_usd"], 6)) for r in self._rows.values()
            ]
        return sorted(rows, key=lambda r: r["cost_usd"], reverse=True)


# Process-wide tracker the router records into.
COST = CostTracker()
