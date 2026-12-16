# Self Improving Coding Agent

An open-source, **self-hosted** GitHub bot that finds errors in your
repository code and fixes them. Your code never leaves your
infrastructure — detection is deterministic AST analysis first, the
LLM runs locally (Ollama) by default, and every action is calibrated
by confidence and verified before it touches your repo.

- **Auto-fix PR** when confidence ≥ 0.85 and the fix is verified
- **Notification** when confidence is 0.60–0.84
- **Silent log** below 0.60
- **Learns** from your accept/reject feedback — precision over
  feedback rounds is the headline metric
- **Gated** by a nightly eval harness (precision and recall ≥ 0.80)

---

## Table of contents

1. [Concepts used](#concepts-used)
2. [Architecture](#architecture)
3. [Prerequisites](#prerequisites)
4. [Install](#install)
5. [Run the demo](#run-the-demo)
6. [Run each piece](#run-each-piece)
7. [Run the tests](#run-the-tests)
8. [Configuration](#configuration)
9. [Results — with caveats](#results--with-caveats)
10. [Troubleshooting](#troubleshooting)
11. [Contributing](#contributing)
12. [License](#license)

---

## Concepts used

### 1. Deterministic detection before any LLM (Tier 1)
Bugs are found by twelve hand-written **AST rules** (RULE001–RULE012)
that walk Python's abstract syntax tree: undefined names, `eval`/
`exec`, bare `except:`, unused imports/variables, mutable default
arguments, `shell=True`, division by literal zero, SQL string
concatenation, hardcoded secrets, unclosed files, broad `except
Exception`. Deterministic means the same code always produces the
same findings — no hallucinated bugs. **Ruff** runs alongside as a
second Tier-1 source; only diagnostics that map to our rules are
imported.

### 2. RAG — retrieval-augmented context
Before triage, the agent retrieves the most relevant code chunks
from *your own repository* (one chunk per top-level function/class)
and attaches them to each finding. Backends: **ChromaDB** with local
IDF-weighted hashed embeddings (4096-dim, fully offline — nothing is
downloaded), **pgvector** in production, and a labelled **TF-IDF**
fallback. Retrieval is top-2 chunks per finding.

### 3. Pluggable LLM triage (Tier 2)
An LLM reviews each deterministic finding — confirm or reject,
adjust confidence, suggest a fix. Providers are interchangeable:
**Ollama** (local, default — `codellama`), **OpenAI**, **vLLM**.
If no backend is reachable, a labelled **rule-based fallback**
reviews instead, so the system always runs and never silently
pretends an LLM was involved. The LLM never *finds* bugs; it only
judges findings Tier 1 already produced.

### 4. LangGraph orchestration
The pipeline is a **LangGraph** state graph with eight nodes:

```
ingest -> detect -> retrieve -> triage -> fix -> verify -> act -> learn
```

State flows node to node as serialisable dicts; a checkpointer
(memory by default, SQLite optional) makes runs resumable and
inspectable by thread id.

### 5. Calibrated action
Confidence decides the action, not vibes:

| Confidence | Action |
|---|---|
| ≥ 0.85 | Auto-fix PR |
| 0.60 – 0.84 | Notification |
| < 0.60 | Silent log |

### 6. Proof-of-exploit gate
An auto-fix is only opened if it is *proven*: the fixed file
compiles, re-scanning shows the rule no longer fires, and the test
suite passes in a **Docker sandbox** (no network, CPU/memory/time
limits, read-only root). Unverified findings are demoted to
notifications. Fixes are applied to a temp copy first — your working
tree is never modified in place.

### 7. Learning loop
Every accept/reject you give on a fix is recorded. Per-rule
precision recalibrates future confidence
(`base × (0.5 + 0.5 × precision)`), so a rule you keep rejecting
stops auto-fixing and starts notifying. Accepted/rejected examples
can be rendered into the next version of the triage prompt — which
only activates if the eval gate still passes.

### 8. Nightly eval gate
A labelled dataset (`ml/eval-datasets`) is scored every night:
precision and recall must both stay ≥ 0.80 or the workflow fails.
No prompt, model, or threshold change ships on a regression.

### 9. Self-hosted by design
Webhook ingress verifies GitHub's HMAC-SHA256 signature, delivery
ids make retries idempotent, scans run in a clone-and-delete temp
workspace, secrets live only in `.env`/Actions secrets/vault, and an
SBOM (`security/sbom`) tracks every dependency. Production shape:
FastAPI + Redis/Celery workers + PostgreSQL/pgvector + Helm.

---

## Architecture

```
apps/            api (FastAPI + webhook) · worker (Celery) ·
                 dashboard (Streamlit) · cli
packages/        twelve agent-* packages:
  agent-core       models, config, storage, feature flags, errors
  agent-detection  RULE001–RULE012, Ruff Tier 1, dedup
  agent-graph      LangGraph workflow, 8 nodes, checkpoints
  agent-llm        Ollama/OpenAI/vLLM providers, router, cost/latency
  agent-rag        chunking, embeddings, Chroma/pgvector/TF-IDF
  agent-action     calibration, GitHub PRs, notify, audit log
  agent-analytics  repo health score, metrics, reports
  agent-eval       eval harness, precision/recall gate
  agent-learning   feedback, calibration, prompt updates
  agent-ingestion  repo walker, git history, webhook parsing, clone
  agent-sandbox    Docker runner, limits, proof-of-exploit
  agent-storage    SQLAlchemy models, repositories, Alembic
plugins/         write your own rule (RULE101+): RULE_ID + check()
config/          dev / staging / prod YAML + logging
ml/              eval datasets, versioned prompts, fine-tuning config
infra/           Docker, Kubernetes, Helm, Terraform
observability/   Prometheus alerts, Grafana dashboard, metrics, tracing
security/        SBOM generation, secrets policy, Gitleaks config
sample_repos/    seeded buggy_calc repo (12 known bugs)
scripts/         eval gate, results/screenshot generators, seed, setup
tests/           unit · integration · contract · e2e · load
tools/           repo health checks (workflows, packages, renames)
```

---

## Prerequisites

- **Python 3.11+** (3.12 recommended)
- **Git**
- Optional: **Ollama** for a real local LLM
  (`ollama pull codellama && ollama serve`) — without it, the
  labelled rule-based fallback runs
- Optional: **Docker** for the sandbox proof-of-exploit gate —
  without it, verification is compile + re-scan only, labelled as such
- Optional: **Redis** for the Celery worker — without it, the worker
  runs synchronously in local mode

## Install

### Linux / macOS / Git Bash / WSL

```bash
git clone https://github.com/rithanya05/Self-improving-coding-agent.git
cd Self-improving-coding-agent
python3 -m venv .venv
source .venv/bin/activate
for pkg in packages/agent-*/; do pip install -e "$pkg"; done
pip install pytest ruff pyyaml pillow fastapi uvicorn streamlit
cp .env.example .env
```

### Windows PowerShell

```powershell
git clone https://github.com/rithanya05/Self-improving-coding-agent.git
cd Self-improving-coding-agent
python -m venv .venv
.venv\Scripts\Activate.ps1
Get-ChildItem packages -Directory | ForEach-Object { pip install -e $_.FullName }
pip install pytest ruff pyyaml pillow fastapi uvicorn streamlit
Copy-Item .env.example .env
```

> The `.sh` scripts in `scripts/` need Git Bash or WSL on Windows.
> Everything else runs natively in PowerShell.

## Run the demo

Scan the seeded repo (12 known bugs) and regenerate all results:

```bash
python scripts/results.py --skip-pytest
python scripts/screenshots.py        # needs pillow
```

Expected: **12 findings, 10 auto-fix + 2 notify, health 0/100**,
eval precision 0.857 / recall 1.0 / gate PASS (see caveats below).
Outputs land in `results/` (`demo_results.json`, `eval_report.md`,
`screenshots/`).

Seed demo data for the dashboard/API:

```bash
python scripts/seed.py
```

## Run each piece

### API + GitHub webhook ingress — http://localhost:8000

```bash
uvicorn apps.api.main:app --port 8000
```

Endpoints: `GET /health`, `POST /scan`, `GET /findings`,
`POST /feedback`, `GET /analytics`, `GET /eval`, `POST /webhook`.
Interactive docs at `/docs`.

```bash
curl -X POST localhost:8000/scan \
  -H "Content-Type: application/json" \
  -d '{"repo_path": "sample_repos/buggy_calc", "apply_fixes": false}'
```

### Dashboard — http://localhost:8501

```bash
streamlit run apps/dashboard/app.py
```

### Worker (production scan queue)

```bash
celery -A apps.worker.main worker --loglevel=info   # needs Redis
```

Without Celery installed, `enqueue()` runs the scan synchronously —
same logic, local mode.

### Eval gate

```bash
python scripts/eval.py --dataset ml/eval-datasets \
  --out results/eval_report.md --fail-under 0.80
echo $?   # 0 = gate passed, 1 = failed
```

### SBOM

```bash
python security/sbom/generate_sbom.py
```

### Repo health checks

```bash
python tools/check_workflows.py   # workflows non-empty + valid YAML
python tools/check_packages.py    # all 12 packages complete
python tools/rename_check.py      # no stale names
```

## Run the tests

```bash
python -m pytest tests -q -m "not load"   # unit+integration+contract+e2e
python -m pytest tests/load -m load       # throughput, manual only
```

## Configuration

Copy `.env.example` to `.env` and fill in your values. Key settings:

| Variable | Default | Meaning |
|---|---|---|
| `AGENT_LLM` | `ollama` | `ollama` \| `openai` \| `vllm` |
| `OLLAMA_URL` / `OLLAMA_MODEL` | `localhost:11434` / `codellama` | local LLM |
| `OPENAI_API_KEY` | — | only if `AGENT_LLM=openai` |
| `GITHUB_TOKEN` | — | auto-fix PRs, private clones |
| `GITHUB_WEBHOOK_SECRET` | — | webhook signature verification |
| `DATABASE_URL` | `sqlite:///agent.db` | PostgreSQL in production |
| `REDIS_URL` | `redis://localhost:6379/0` | worker queue |
| `AGENT_ENABLE_LLM/RAG/SANDBOX/AUTO_FIX` | `1/1/0/1` | feature flags |

Environment configs live in `config/dev.yaml`, `staging.yaml`,
`prod.yaml`. Secrets policy: `security/secrets/README.md`.

## Results — with caveats

- Seeded 12-bug demo repo: **12/12 found, precision/recall/F1 1.0,
  10 auto-fix + 2 notify**. That is a seeded repo, not arbitrary code.
- Labelled eval set (8 cases): precision **0.857**, recall **1.0**,
  F1 **0.923**, gate passes. The one false positive is a known label
  gap in eval-003, not a rule bug.
- Demo runs use the labelled rule-based LLM fallback unless a real
  backend is reachable; `results/demo_results.json` records which
  provider actually ran. No LLM inference is claimed otherwise.
- Docker sandbox and PostgreSQL/pgvector paths are production
  targets; the demo runs on SQLite + compile/re-scan verification.

## Troubleshooting

- **`ModuleNotFoundError: agent_core`** — packages aren't installed
  or the venv isn't active. Re-run the install loop; in VS Code,
  select the `.venv` interpreter.
- **Red squiggles / "1" badges in VS Code** — editor path issue, not
  a code error. Add `packages/agent-*` to
  `python.analysis.extraPaths` in `.vscode/settings.json`.
- **LLM shows `rulebased-fallback`** — Ollama isn't reachable.
  `ollama serve` and `ollama pull codellama`, or accept the fallback.
- **GitHub workflows fail instantly** — check the workflow files
  aren't empty: `python tools/check_workflows.py`.
- **`make` not found / "missing separator"** — Windows: use Git
  Bash/WSL, and Makefile recipes need real Tab characters.

## Contributing

See `CONTRIBUTING.md`. New detection rules need a snippet test in
`tests/unit/test_rules.py`, a seeded ground-truth entry, and a
passing nightly eval gate. Plugin rules start at RULE101 — see
`plugins/examples/example-rule`.

## License

MIT — see `LICENSE`.
