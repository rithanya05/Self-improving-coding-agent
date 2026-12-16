# Tools

Developer utilities for maintaining this repo. Not shipped, not
imported by the agent, not run in production.

| Tool | Guards against | Run |
|---|---|---|
| `check_workflows.py` | Empty/invalid workflow files pushed to GitHub (happened: five 0-byte files failed every run) | before pushing workflow changes |
| `check_packages.py` | Missing `pyproject.toml`/inner package breaking CI's editable-install loop | after adding a package |
| `rename_check.py` | Stale names (`codeguard`, `CG0xx`, `retrieve_rag`) surviving the rename | before releases |
