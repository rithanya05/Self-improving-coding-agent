# API

FastAPI app in `apps/api/` (routes split per resource, `main.py`
only assembles). Run: `python -m uvicorn apps.api.main:app --port 8000`,
interactive docs at `http://localhost:8000/docs`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | liveness check |
| POST | `/scan` | scan a repo path, return findings + health |
| GET | `/findings` | list persisted findings |
| POST | `/feedback` | accept/reject a rule's finding |
| GET | `/analytics` | scan summary metrics |
| GET | `/eval` | eval gate result on the seeded repo |
| POST | `/webhook` | GitHub webhook ingress |

`/webhook` verifies the HMAC signature when
`GITHUB_WEBHOOK_SECRET` is set and drops duplicate deliveries by
delivery id, so a retried webhook is never double-scanned. Scans
run through the same LangGraph flow as the CLI; in production the
worker (`apps/worker/`, Celery + Redis) executes them, locally
they run synchronously.
