# Getting started

## Install (Windows PowerShell)

```powershell
cd "C:\Users\HP\New folder (2)\Self-improving-coding-agent"
python -m venv .venv
.venv\Scripts\Activate.ps1
Get-ChildItem packages -Directory | ForEach-Object { pip install -e $_.FullName }
pip install fastapi uvicorn httpx streamlit pyyaml pillow pytest ruff
```

Linux/macOS/Git Bash: `source .venv/bin/activate`, then
`for pkg in packages/*/; do pip install -e "$pkg"; done`.

## First scan — expected output

```powershell
python -m apps.cli.main scan sample_repos/buggy_calc --apply-fixes
```

12 findings, health 0/100, 10 auto-fix + 2 notify, last line
`LLM: rulebased-fallback  RAG: tfidf` when Ollama is not running.
That fallback label is expected, not an error.

## Result files and screenshots

```powershell
python scripts/results.py
python scripts/screenshots.py
```

Writes `results/demo_results.json`, `results/eval_report.md`, and
five PNGs in `results/screenshots/`.

## API and dashboard

```powershell
python -m uvicorn apps.api.main:app --port 8000   # http://localhost:8000/docs
python -m streamlit run apps/dashboard/app.py     # http://localhost:8501
```

Use `python -m <tool>` so the venv's copy always runs.

## Tests

```powershell
python -m pytest tests -q -m "not load"
```

Expected: 27 passed (28 with the load test).
