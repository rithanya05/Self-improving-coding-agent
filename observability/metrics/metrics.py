"""observability/metrics/metrics.py — the metric definitions.

These are the exact names alerts.yaml and dashboards/overview.json query,
so the three files must stay in step:
  alerts only: agent_precision, agent_eval_gate_pass, agent_queue_depth,
    agent_llm_errors_total, agent_scan_duration_seconds
  dashboard only: agent_findings_total (Findings by severity),
    agent_actions_total (auto-fix vs notify vs log),
    agent_llm_cost_dollars_total (LLM cost, last hour)
The dashboard's three extra panels query metrics this file must define —
without them those panels stay empty.

Dependency note: prometheus_client is NOT in requirements.txt yet (checked
2026-12-08). If it is installed the real Prometheus metrics are used; if
not, the small in-memory stand-ins below keep the same method names
(.set / .inc / .observe), so the app still runs and the values are still
readable through metrics_text(). Add `prometheus_client` to
requirements.txt to get a real /metrics scrape endpoint.
"""
from __future__ import annotations

import time
from contextlib import contextmanager

try:
    from prometheus_client import (  # type: ignore[import-not-found]
        REGISTRY,
        Counter,
        Gauge,
        Histogram,
        generate_latest,
    )
    _PROMETHEUS = True
except ImportError:  # pragma: no cover - exercised when the dep is absent
    _PROMETHEUS = False

    class _Gauge:
        def __init__(self, *args, **kwargs):
            self._value = 0.0

        def set(self, value):
            self._value = float(value)

        def inc(self, amount=1.0):
            self._value += amount

        def dec(self, amount=1.0):
            self._value -= amount

    class _Counter:
        def __init__(self, *args, **kwargs):
            self._value = 0.0
            self._labelled = {}  # {frozenset of (name, value): count}

        def inc(self, amount=1.0):
            self._value += amount

        def labels(self, **kwargs):
            return _LabelledCounter(self, kwargs)

    class _LabelledCounter:
        """One label combination of a fallback counter, e.g. severity="high".

        Mirrors prometheus_client's Counter.labels(...).inc() call shape
        so call sites don't need to know which backend is in use.
        """

        def __init__(self, parent, labels):
            self._parent = parent
            self._key = frozenset(labels.items())

        def inc(self, amount=1.0):
            d = self._parent._labelled
            d[self._key] = d.get(self._key, 0.0) + amount

    class _Histogram:
        def __init__(self, *args, **kwargs):
            self._count = 0
            self._sum = 0.0

        def observe(self, value):
            self._count += 1
            self._sum += float(value)

    Gauge, Counter, Histogram = _Gauge, _Counter, _Histogram  # noqa: F811
    REGISTRY = None

    def generate_latest(registry=None):  # noqa: F811
        return b"# prometheus_client not installed; in-memory values only\n"


# --- The five metrics alerts.yaml queries (names must match exactly) ---

# Headline learning-loop metric: accepted / total feedback so far.
# Updated from learning.learning_summary() via refresh_precision().
agent_precision = Gauge(
    "agent_precision", "Precision over feedback rounds (accepted / total)")

# 1 = latest nightly eval passed the precision/recall gate, 0 = failed.
agent_eval_gate_pass = Gauge(
    "agent_eval_gate_pass", "1 if the latest nightly eval passed, else 0")

# Jobs waiting for a worker; alert fires above 100 for 10m.
agent_queue_depth = Gauge(
    "agent_queue_depth", "Scan jobs currently waiting in the queue")

# LLM call failures; alert fires when rate over 5m exceeds 0.05/s.
agent_llm_errors_total = Counter(
    "agent_llm_errors_total", "Total LLM call errors")

# Scan wall time; alerts use p95 of the 5m rate, threshold 120s.
agent_scan_duration_seconds = Histogram(
    "agent_scan_duration_seconds", "Scan duration in seconds",
    buckets=(1, 5, 10, 30, 60, 120, 300, 600))


# --- The three metrics only the dashboard queries (names must match) ---

# Findings recorded, split by rule and severity. The dashboard sums by
# severity for the "Findings by severity" panel, so both labels must be
# present on every increment — record_finding() below does that.
agent_findings_total = Counter(
    "agent_findings_total", "Total findings recorded",
    ["rule", "severity"])

# Actions taken, split by calibrated action. The dashboard sums by action
# for the "auto-fix vs notify vs log" panel; values are "auto-fix",
# "notify" and "log" — the same words calibration.py / act.py use.
agent_actions_total = Counter(
    "agent_actions_total", "Total actions taken", ["action"])

# LLM spend in dollars; the dashboard shows increase() over the last
# hour. record_llm_cost() adds the cost of one call.
agent_llm_cost_dollars_total = Counter(
    "agent_llm_cost_dollars_total", "Total LLM cost in dollars")


# --- Helpers: one call per event, so call sites stay one-liners ---

def refresh_precision(conn) -> float | None:
    """Recompute agent_precision from the feedback table and set the gauge.

    `conn` is a sqlite3 connection (storage.connect). This is the same
    accepted / total ratio learning.precision_over_rounds() computes,
    read directly here so this module stays standalone under
    observability/ instead of importing from the learning package.
    Returns the new precision, or None when there is no feedback yet
    (gauge left alone).
    """
    rows = conn.execute("SELECT verdict FROM feedback ORDER BY id").fetchall()
    total = len(rows)
    if not total:
        return None
    accepted = sum(1 for r in rows if r["verdict"] == "accept")
    precision = round(accepted / total, 3)
    agent_precision.set(precision)
    return precision


def record_eval_gate(passed: bool) -> None:
    agent_eval_gate_pass.set(1 if passed else 0)


def set_queue_depth(depth: int) -> None:
    agent_queue_depth.set(depth)


def record_llm_error() -> None:
    agent_llm_errors_total.inc()


def record_finding(rule: str, severity: str) -> None:
    """One finding, e.g. record_finding("RULE001", "high")."""
    agent_findings_total.labels(rule=rule, severity=severity).inc()


def record_action(action: str) -> None:
    """One calibrated action: "auto-fix", "notify" or "log"."""
    if action not in ("auto-fix", "notify", "log"):
        raise ValueError(f"unknown action {action!r}; expected "
                         "'auto-fix', 'notify' or 'log'")
    agent_actions_total.labels(action=action).inc()


def record_llm_cost(dollars: float) -> None:
    """Add the cost of one LLM call, in dollars."""
    agent_llm_cost_dollars_total.inc(dollars)


@contextmanager
def timed_scan():
    """Time one scan and observe it: `with timed_scan(): run_scan(...)`."""
    start = time.monotonic()
    try:
        yield
    finally:
        agent_scan_duration_seconds.observe(time.monotonic() - start)


def metrics_text() -> bytes:
    """Prometheus exposition text for a /metrics endpoint (or b'' fallback)."""
    if _PROMETHEUS:
        return generate_latest(REGISTRY)
    lines = [
        "# TYPE agent_precision gauge",
        f"agent_precision {agent_precision._value}",
        "# TYPE agent_eval_gate_pass gauge",
        f"agent_eval_gate_pass {agent_eval_gate_pass._value}",
        "# TYPE agent_queue_depth gauge",
        f"agent_queue_depth {agent_queue_depth._value}",
        "# TYPE agent_llm_errors_total counter",
        f"agent_llm_errors_total {agent_llm_errors_total._value}",
        "# TYPE agent_scan_duration_seconds histogram",
        f"agent_scan_duration_seconds_count {agent_scan_duration_seconds._count}",
        f"agent_scan_duration_seconds_sum {agent_scan_duration_seconds._sum}",
        "# TYPE agent_findings_total counter",
        "# TYPE agent_actions_total counter",
        "# TYPE agent_llm_cost_dollars_total counter",
        f"agent_llm_cost_dollars_total "
        f"{agent_llm_cost_dollars_total._value}",
    ]
    for name, counter in (("agent_findings_total", agent_findings_total),
                          ("agent_actions_total", agent_actions_total)):
        for key, value in sorted(counter._labelled.items()):
            labels = ",".join(f'{k}="{v}"' for k, v in sorted(key))
            lines.append(f"{name}{{{labels}}} {value}")
    return ("\n".join(lines) + "\n").encode()
