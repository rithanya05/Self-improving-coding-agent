"""observability/tracing/tracing.py — OpenTelemetry setup.

One scan followed across API -> queue -> worker -> graph nodes, so a slow
or failed scan can be traced step by step. Node names match graph.py
exactly: ingest, detect, retrieve, triage, fix, verify, act, learn.

Dependency note: opentelemetry-api/sdk + the OTLP exporter are present
in the reference build's .venv (1.45.2, checked 2026-12-08) but are NOT
in requirements.txt yet — add opentelemetry-api, opentelemetry-sdk and
opentelemetry-exporter-otlp there to use this for real. If the SDK is
not installed, every helper below degrades to a silent no-op, so
importing this module can never break a scan.
"""
from __future__ import annotations

import os
from contextlib import contextmanager

# Graph node order, copied from graph.py (build_graph) — keep in step.
GRAPH_NODES = ["ingest", "detect", "retrieve", "triage",
               "fix", "verify", "act", "learn"]

try:
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
        OTLPSpanExporter,
    )
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import (
        BatchSpanProcessor,
        ConsoleSpanExporter,
    )
    _OTEL = True
except ImportError:  # pragma: no cover - exercised when the SDK is absent
    _OTEL = False
    trace = None  # type: ignore[assignment]


def setup_tracing(service_name: str = "self-improving-agent",
                  endpoint: str | None = None) -> bool:
    """Configure tracing once at startup. Returns True if tracing is live.

    Spans go to the OTLP endpoint in OTEL_EXPORTER_OTLP_ENDPOINT when
    set; with AGENT_TRACE_CONSOLE=1 they print to stdout instead;
    with neither set, spans are created but not exported. Safe to call
    twice — the second call is a no-op.
    """
    if not _OTEL:
        return False
    if isinstance(trace.get_tracer_provider(), TracerProvider):
        return True  # already configured
    endpoint = endpoint or os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT")
    provider = TracerProvider(
        resource=Resource.create({"service.name": service_name}))
    if endpoint:
        provider.add_span_processor(
            BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint)))
    elif os.environ.get("AGENT_TRACE_CONSOLE") == "1":
        provider.add_span_processor(
            BatchSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)
    return True


def _tracer():
    if not _OTEL:
        return None
    return trace.get_tracer("self-improving-agent")


@contextmanager
def scan_trace(repo_path: str):
    """Parent span for one whole scan: `with scan_trace(repo): run_scan(...)`.

    Inside it, wrap each graph node with trace_node(name) to get the
    API -> queue -> worker -> node chain the layout promises.
    """
    tracer = _tracer()
    if tracer is None:
        yield
        return
    with tracer.start_as_current_span(
            "scan", attributes={"agent.repo": str(repo_path)}):
        yield


@contextmanager
def trace_node(name: str, **attributes):
    """Child span for one graph node; `name` must be one of GRAPH_NODES."""
    if name not in GRAPH_NODES:
        raise ValueError(f"unknown graph node {name!r}; expected one of "
                         f"{GRAPH_NODES}")
    tracer = _tracer()
    if tracer is None:
        yield
        return
    with tracer.start_as_current_span(name, attributes=attributes):
        yield


def trace_graph_nodes() -> list[str]:
    """The node names, in run order — for wiring spans to the real graph."""
    return list(GRAPH_NODES)
