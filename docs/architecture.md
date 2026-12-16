# Architecture

Seven modules: trigger/ingestion, two-tier detection, dedup+triage,
calibrated action, root-cause attribution, learning loop, and
repo-health analytics. A nightly eval harness gates every prompt,
model, or threshold change.

## LangGraph flow

```
ingest -> detect -> retrieve -> triage -> fix -> verify -> act -> learn
```

- **ingest** — collect the repo's Python files and a health summary.
- **detect** — Tier 1 deterministic AST rules (RULE001–RULE012) plus
  Ruff; syntax errors become RULE000. No LLM is involved yet.
- **retrieve** — top-2 RAG context chunks per finding (ChromaDB,
  pgvector, or labelled TF-IDF fallback).
- **triage** — Tier 2 LLM review (Ollama / OpenAI / vLLM, or the
  labelled rule-based fallback) adjusts confidence and suggests fixes.
- **fix** — template fixes applied bottom-up on a temp repo copy,
  each candidate compile-checked.
- **verify** — proof-of-exploit gate: an auto-fix keeps its action
  only if the fixed file exists and compiles, else it is demoted
  to notify.
- **act** — calibrated action (below): branch/commit/PR, notify, or
  silent log; every action is audited.
- **learn** — persist findings; accept/reject feedback updates
  per-rule precision, the headline metric.

## Calibrated action

| Confidence | Action |
|---|---|
| >= 0.85 and verified | `auto-fix` (PR) |
| 0.60–0.84 | `notify` |
| < 0.60 | `log` (silent) |

## Packages

Twelve `packages/agent-*`: action, analytics, core, detection,
eval, graph, ingestion, learning, llm, rag, sandbox, storage.
Apps in `apps/`: api, worker, dashboard, cli.

## Honest limits

Precision/recall 1.0 is on the seeded 12-bug repo only. The demo
runs the labelled rule-based fallback when Ollama is unreachable.
Docker/Kubernetes/Helm/Terraform are production-target scaffolding,
YAML-checked but not deploy-verified.
