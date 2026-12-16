# Makefile — one-word commands for common tasks.
# Needs GNU make: Linux/macOS built in; on Windows use Git Bash/WSL
# (or run the underlying command directly in PowerShell).

PYTHON ?= python
PIP ?= pip

.PHONY: help setup test lint format eval demo api dashboard worker sbom check clean

help:  ## list targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/ —/'

setup:  ## editable-install all 12 packages + dev tools
	@for pkg in packages/agent-*/; do $(PIP) install -e "$$pkg"; done
	$(PIP) install pytest ruff pre-commit pyyaml pillow
	pre-commit install

test:  ## run the test suite (load tests excluded)
	$(PYTHON) -m pytest tests -q -m "not load"

lint:  ## ruff check + format check (same as CI)
	ruff check packages apps
	ruff format --check packages apps

format:  ## auto-format with ruff
	ruff format packages apps
	ruff check --fix packages apps

eval:  ## nightly eval gate (precision/recall >= 0.80)
	$(PYTHON) scripts/eval.py --dataset ml/eval-datasets \
		--out results/eval_report.md --fail-under 0.80

demo:  ## regenerate results/ + screenshots from a real run
	$(PYTHON) scripts/results.py
	$(PYTHON) scripts/screenshots.py

api:  ## run the FastAPI ingress on :8000
	uvicorn apps.api.main:app --port 8000

dashboard:  ## run the Streamlit dashboard on :8501
	streamlit run apps/dashboard/app.py

worker:  ## run the Celery scan worker (needs Redis)
	celery -A apps.worker.main worker --loglevel=info

sbom:  ## regenerate SBOM + vulnerability report
	$(PYTHON) security/sbom/generate_sbom.py

check:  ## repo health: workflows, packages, stale names
	$(PYTHON) tools/check_workflows.py
	$(PYTHON) tools/check_packages.py
	$(PYTHON) tools/rename_check.py

clean:  ## remove caches and runtime data
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .ruff_cache htmlcov coverage.xml
