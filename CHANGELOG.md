# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Monorepo layout: `apps/` (api, worker, dashboard, cli) and `packages/agent-*`
- Per-environment config (`config/dev.yaml`, `config/staging.yaml`,
  `config/prod.yaml`, `config/logging.yaml`)
- GitHub automation: CI, nightly eval gate, release, security scanning,
  manual staging/prod deploy
- CODEOWNERS, Dependabot, pull request template, pre-commit hooks
- Basic stdlib-only prototype (18 files, 6 rules; 6/6 bugs found, 8/8 tests)

### Changed
- Project name is Self Improving Coding Agent (CodeGuard was a working title)
- Packages renamed to `agent-*`; detection rules renamed to `RULE001`–`RULE012`

## [0.1.0] - 2026-11-14

### Added
- Working app: self-hosted GitHub bot that finds errors in repo code and fixes them
- Two-tier detection: 12 deterministic AST rules plus pluggable LLM
  (local Ollama codellama, with a rule-based fallback)
- LangGraph pipeline: ingest → detect → retrieve RAG → triage → fix →
  verify → act → learn
- Calibrated action: auto-fix PR at confidence ≥ 0.85, notify at 0.60–0.84,
  silent log below 0.60
- Learning loop from accept/reject feedback; precision over feedback rounds
  as the headline metric
- RAG over past fixes (ChromaDB, local hashed embeddings); storage in SQLite
- FastAPI endpoints (`/health`, `/scan`, `/findings`, `/feedback`,
  `/analytics`, `/eval`) and Streamlit dashboard
- CLI (`scan`, `feedback`, `report`) and seeded `buggy_calc` repo
  with 12 known bugs
- Nightly eval harness gating changes at precision ≥ 0.80
- Draft project report and 19-slide review PPT with real result screenshots

### Verified
- Demo on `buggy_calc`: 12/12 bugs found, precision/recall/F1 1.0,
  10 auto-fix + 2 notify; 18/18 pytest tests passed

_Note: the 1.0 numbers are on the seeded 12-bug repo only, and the sandbox
run used the rule-based fallback because Ollama was not reachable._
