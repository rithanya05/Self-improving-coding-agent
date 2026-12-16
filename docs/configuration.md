# Configuration

Per-environment YAML in `config/`: `dev.yaml`, `staging.yaml`,
`prod.yaml`, plus shared `logging.yaml`. Top-level keys:
`environment`, `llm`, `detection`, `rag`, `storage`, `sandbox`,
`eval`, `logging`. Thresholds live at
`detection.auto_fix_confidence` (0.85) and
`detection.notify_confidence` (0.60). `${VAR}` values are expanded
from the environment by the loader — secrets never sit in YAML.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `AGENT_LLM` | `ollama` | `ollama` / `openai` / `vllm` |
| `OLLAMA_URL` | `http://localhost:11434` | local LLM endpoint |
| `OLLAMA_MODEL` | `codellama` | local model |
| `OPENAI_API_KEY` | — | only for the OpenAI provider |
| `DATABASE_URL` | `sqlite:///agent.db` | PostgreSQL in production |
| `GITHUB_TOKEN` | — | clone private repos, open PRs |
| `GITHUB_WEBHOOK_SECRET` | — | HMAC webhook verification |
| `AGENT_ENABLE_LLM` | `1` | feature flag |
| `AGENT_ENABLE_RAG` | `1` | feature flag |
| `AGENT_ENABLE_SANDBOX` | `0` | Docker sandbox gate |
| `AGENT_ENABLE_AUTO_FIX` | `1` | feature flag |
| `AGENT_RAG` | `auto` | chroma -> tfidf labelled fallback |
| `AGENT_WORKSPACE_MAX_AGE_HOURS` | `24` | stale clone cleanup |

Copy `.env.example` to `.env` for local runs. `.env` is gitignored
and dockerignored — it must never reach git or an image layer.
