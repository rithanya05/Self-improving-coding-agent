"""agent_llm/latency_tracker.py — how slow is each LLM backend?

Records every provider call's duration so the dashboard and router
can answer "is Ollama keeping up, or should this route elsewhere?".
In-memory and process-wide: latencies are operational data, not
history — Prometheus (observability/) is where they persist.

Percentiles use the nearest-rank method: p95 is the value 95% of
calls came in under, which is the number that matters for scan
timeouts (a mean hides the slow tail).
"""

from __future__ import annotations

import threading
import time
from contextlib import contextmanager

__all__ = ["LatencyTracker", "LATENCY"]


class LatencyTracker:
    def __init__(self):
        self._samples: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def record(self, provider: str, seconds: float) -> None:
        with self._lock:
            self._samples.setdefault(provider, []).append(seconds)

    @contextmanager
    def timed(self, provider: str):
        """Time a block and record it under the provider's name.

        with LATENCY.timed("ollama"):
            result = provider.review(finding, ctx)
        """
        start = time.perf_counter()
        try:
            yield
        finally:
            self.record(provider, time.perf_counter() - start)

    def stats(self, provider: str) -> dict:
        """Count/mean/p50/p95/max for one provider; zeros if unseen."""
        with self._lock:
            samples = sorted(self._samples.get(provider, []))
        if not samples:
            return {
                "provider": provider,
                "count": 0,
                "mean": 0.0,
                "p50": 0.0,
                "p95": 0.0,
                "max": 0.0,
            }
        return {
            "provider": provider,
            "count": len(samples),
            "mean": round(sum(samples) / len(samples), 3),
            "p50": round(self._percentile(samples, 50), 3),
            "p95": round(self._percentile(samples, 95), 3),
            "max": round(samples[-1], 3),
        }

    def summary(self) -> list[dict]:
        """Stats for every provider seen, slowest p95 first."""
        with self._lock:
            providers = list(self._samples)
        return sorted(
            (self.stats(p) for p in providers), key=lambda s: s["p95"], reverse=True
        )

    @staticmethod
    def _percentile(sorted_samples: list[float], pct: float) -> float:
        # nearest-rank: the smallest value at least pct% of samples
        # are less than or equal to
        rank = max(1, -(-len(sorted_samples) * pct // 100))  # ceil
        return sorted_samples[min(int(rank), len(sorted_samples)) - 1]


# Process-wide tracker the router records into.
LATENCY = LatencyTracker()
