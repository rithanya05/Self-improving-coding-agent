# Secrets policy

This folder contains **no secrets** — only templates and scanner
config. Real values live in exactly three places:

| Secret | Local dev | CI / production |
|---|---|---|
| `GITHUB_TOKEN` | `.env` (gitignored) | GitHub Actions secret |
| `GITHUB_WEBHOOK_SECRET` | `.env` (gitignored) | GitHub Actions secret / vault |
| `OPENAI_API_KEY` | `.env` (gitignored) | GitHub Actions secret / vault |
| `DATABASE_URL` | `.env` (gitignored) | vault / platform env |
| `KUBE_CONFIG` | never on disk in repo | GitHub Actions secret |

Rules:

1. Copy `.env.example` to `.env` at the repo root and fill in real
   values there. `.env` is gitignored — verify with
   `git check-ignore .env` before your first commit.
2. Never paste a real key into code, config YAML, tests, issues,
   or chat. Config files reference `${VAR}` placeholders only.
3. The `security.yml` workflow runs Gitleaks on every push; a
   committed secret fails CI. Treat a failure as a leak: rotate
   the key first, then remove it from history.
4. Rotate any key that was ever committed, shared, or screenshotted
   — deleting the commit is not enough.
5. Least privilege: `GITHUB_TOKEN` needs repo contents + pull
   requests write for auto-fix PRs, nothing more.
