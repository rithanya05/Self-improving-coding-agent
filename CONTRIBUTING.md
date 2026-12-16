# Contributing to Self Improving Coding Agent

Thanks for helping out. This guide covers setup, how to add a rule,
and how to get a pull request merged.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install pre-commit
pre-commit install
```

## Running the checks

```powershell
ruff check packages apps
ruff format --check packages apps
pytest
python run_demo.py
```

All four must pass before you open a PR. Pre-commit runs the Ruff
checks automatically on every commit; CI runs the same checks again.

## Adding a detection rule

1. Create one file per rule: `packages/agent-detection/rules/RULE013.py`
   (take the next free number). A rule has an id, a severity, the
   pattern it detects, and a safe fix template.
2. Register it in the detection package's rule list.
3. Add a test in `tests/unit/` that proves it fires on the buggy
   pattern and stays quiet on clean code.
4. Add the bug to the seeded `sample_repos/buggy_calc/` repo and to
   its `ground_truth.json`.
5. Run `pytest` and `python run_demo.py`. The eval gate (precision
   ≥ 0.80) must still pass.

## Opening a pull request

- Branch from `main`, one change per PR, and fill in the pull request
  template.
- CI must pass (Ruff + pytest), and the area's code owner must review it.
- Changes to prompts, thresholds, or rules also need the nightly eval
  gate to pass.
- Add a line to `CHANGELOG.md` under `[Unreleased]`.

## Safety rules

- **Auto-fix changes must be reproducible.** Only reproducible findings
  qualify for auto-fix PRs — that is the proof-of-exploit gate. If a
  fix can't be verified, it goes to notify or log, never to auto-fix.
- **Never commit secrets, tokens, or API keys.** If one slips in,
  tell a maintainer immediately so it can be revoked and purged.
- **Code stays on your machine.** This project is self-hosted by
  design — don't send repository code to external services.
- **Be respectful.** Disagree with the idea, not the person.
