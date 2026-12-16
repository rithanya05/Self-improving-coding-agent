# Self Improving Coding Agent — Documentation

A self-hosted GitHub bot that finds errors in repository code and
fixes them. Your code never leaves your infrastructure: detection is
deterministic and local, and the LLM (Ollama by default) runs on your
own machine.

- [Getting started](getting-started.md) — install and first scan
- [Architecture](architecture.md) — the seven modules and the
  LangGraph flow
- [Rules](rules.md) — the RULE001–RULE012 catalogue
- [Configuration](configuration.md) — `config/*.yaml` and env vars
- [API](api.md) — FastAPI endpoints
- [Deployment](deployment.md) — Docker, Kubernetes, Helm, Terraform
- [Contributing](contributing.md) — how to add a rule or plugin

The root [README](../README.md) is the quick tour; these pages are
the reference.
