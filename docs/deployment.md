# Deployment

Production-target scaffolding: YAML/HCL-checked, not yet
deploy-verified on a real cluster.

## Docker (one host)

```powershell
docker compose -f infra/docker/compose.dev.yml up --build   # development
docker compose -f infra/docker/compose.prod.yml up -d       # production
```

Images build from `infra/docker/Dockerfile.api|worker|dashboard`;
`release.yml` publishes them to GHCR on `v*` tags.

## Kubernetes (Kustomize)

```bash
kubectl apply -k infra/kubernetes/overlays/dev      # 1/1/1 replicas
kubectl apply -k infra/kubernetes/overlays/staging
kubectl apply -k infra/kubernetes/overlays/prod     # api 3, worker 4
```

Shared manifests live in `infra/kubernetes/base/`; overlays only
change prefix, replicas, and image tags. Secrets
(`DATABASE_URL`, `GITHUB_TOKEN`, `GITHUB_WEBHOOK_SECRET`) come
from the `agent-secrets` Secret, never a ConfigMap.

## Helm (optional alternative)

`infra/helm/self-improving-agent/` does the same per-environment
job as the Kustomize overlays; keep it only if you want
`deploy.yml`'s Helm step as written. It expects
`values-staging.yaml` / `values-prod.yaml` (both included).

## Terraform

`infra/terraform/modules/{cluster,database,registry}` are reusable
blocks; `environments/{staging,prod}` call them with different
sizes. Provider-agnostic skeletons — the real cloud resources are
commented placeholders until a cloud (AWS/GCP/Azure) is picked.
State must live in a remote backend with locking.

## Database migrations

```bash
bash scripts/migrate.sh   # alembic -c alembic.ini upgrade head
```

Root `alembic.ini` points `script_location` at
`packages/agent-storage/agent_storage/alembic`.
