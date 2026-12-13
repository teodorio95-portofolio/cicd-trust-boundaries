After the TanStack (May 2026) and HashiCorp (Dec 2026, HCSEC-2026-64 — still under investigation as of 2026-12-13) CI incidents, I audited my own GitHub org instead of assuming "single owner = safe."

Across 20 repos and 13 workflows, zizmor + actionlint + gh api surfaced real gaps:
- 40 actions pinned by mutable tag across secret-bearing workflows
- Zero Environments or branch rulesets on main (repo secrets reachable from any dispatchable ref)
- 19 checkouts persisting GITHUB_TOKEN into .git/config — including next to AI coding agent steps
- A release image build reusing BuildKit cache from a smoke job

I hardened 8 repos (verified SHA pins, permissions: {}, persist-credentials: false, prod env on main, rulesets on 15 public repos) and rolled out a reusable zizmor + actionlint gate (--no-ignores) to all 8.

Before merge, the gate caught a high-severity cache-poisoning bug in planificator-nunta (setup-node npm cache in a tag-publishing workflow) and forced a fix.

Core lesson: CI bots, runners, and AI coding agents are one non-human-identity problem. And remember: OIDC removes static secrets, not runtime compromise once code runs in a privileged job.

Repo (with GitLab CI parity & inert fixtures): [REPO_LINK]

#DevSecOps #GitHubActions #CICDSecurity
