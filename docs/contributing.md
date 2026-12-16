# Contributing

The full guide is the root [CONTRIBUTING.md](../CONTRIBUTING.md).
The short version:

- Deterministic detection before any LLM: a new check starts as an
  AST rule (RULE013+) or a plugin rule (RULE101+), never a prompt.
- Every rule ships with a seeded bug in
  `sample_repos/buggy_calc/ground_truth.json` and a labelled case
  in `ml/eval-datasets/eval_cases.json`.
- Auto-fix requires the proof-of-exploit gate: only reproducible,
  verified findings may auto-fix; the rest notify or log.
- Prompt changes are new versions (`ml/prompts/detect/v2.md`,
  registered as candidate in `ml/registry.yaml`) and become active
  only if the nightly eval keeps precision and recall >= 0.80.
- Run before pushing: `python -m pytest tests -q -m "not load"`,
  `python tools/check_workflows.py`,
  `python tools/check_packages.py`, `python tools/rename_check.py`.
- No secrets in code, config, or values files — env vars and
  Kubernetes/CI secrets only.
