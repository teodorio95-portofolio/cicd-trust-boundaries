After TanStack (May 2026) and HashiCorp (Dec 2026, HCSEC-2026-64 — link between HCP Terraform access and CI activity unresolved, under investigation as of 2026-12-13), I audited my GitHub org instead of assuming "single owner = safe."

Across 20 repos and 13 workflows, zizmor + actionlint + gh api surfaced real gaps:
- 40 actions pinned by mutable tag across secret-bearing workflows
- Zero Environments or branch rulesets on main (repo secrets reachable from any ref)
- 19 checkouts persisting git credentials by default — including next to AI agent steps
- A release image build reusing BuildKit cache from a smoke job

I hardened 8 repos (SHA pins, permissions: {}, persist-credentials: false, prod env on main, rulesets on 15 public repos) and wired a reusable zizmor + actionlint gate (--no-ignores) on workflow changes in all 8.

Before merge, it flagged a high-severity static cache-poisoning finding in planificator-nunta (removed cache: npm + set package-manager-cache: false).

Core lesson: CI bots, runners, and AI coding agents are one non-human-identity problem. OIDC replaces static cloud credentials on the configured auth path, not runtime compromise in a privileged job.

Repo (with GitLab CI parity & inert fixtures): [REPO_LINK]

#DevSecOps #GitHubActions #CICDSecurity
