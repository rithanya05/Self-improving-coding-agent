# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | ✅ |
| < 0.1 | ❌ |

## Reporting a vulnerability

Please **do not** open a public issue for security vulnerabilities.

Report privately via GitHub: **Security → Report a vulnerability**
(private vulnerability reporting) on this repository. Include:

- What the vulnerability is and where (file/endpoint)
- Steps to reproduce
- Impact you believe it has

You can expect an acknowledgement within 7 days. Fixes are released
as patch versions, with credit to the reporter unless anonymity is
requested.

## Security model

This agent runs self-hosted and executes fixes against your code, so
its own security posture matters:

- **Your code never leaves your infrastructure.** Detection is local
  AST analysis; the default LLM is local Ollama. Cloud LLM providers
  are opt-in and receive only the finding snippet + retrieved context.
- **Webhook ingress** verifies GitHub's HMAC-SHA256 signature
  (`GITHUB_WEBHOOK_SECRET`) before parsing; delivery ids make
  retries idempotent.
- **Proof-of-exploit gate:** auto-fix PRs open only for verified
  fixes (compiles, rule no longer fires, tests pass). Test execution
  runs in a Docker sandbox — no network, CPU/memory/time limits,
  read-only root filesystem. Code is never executed on the host by
  the sandbox path.
- **Secrets** live only in `.env` (gitignored), GitHub Actions
  secrets, or a vault — never in the repo. Gitleaks scans every push
  (`security/secrets/gitleaks.toml`); see
  `security/secrets/README.md`.
- **Least privilege:** `GITHUB_TOKEN` needs only contents + pull
  requests write on target repos.
- **Supply chain:** an SBOM is generated per release
  (`security/sbom/`), dependencies are audited with pip-audit, and
  the `security.yml` workflow runs Bandit, pip-audit, and Gitleaks
  on every push and weekly.

## Out of scope

- Findings the agent reports in *your* code (that's the product —
  file those as normal issues if a rule misfires)
- Vulnerabilities in optional third-party LLM providers
- The seeded `sample_repos/buggy_calc` bugs — they are intentional
  test fixtures, including the fake hardcoded secret
