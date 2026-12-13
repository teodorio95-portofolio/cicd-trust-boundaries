# Hardening log: `finance-digest`

- **Visibility / plan:** public, GitHub Free
- **Workflows in scope:** `.github/workflows/digest.yml`, `.github/workflows/probe.yml`
- **Status / date:** verified · 2026-12-13 (run green: scoped push `data: pushed`, email sent, no `##[error]`)
- **Evidence:** PR https://github.com/teodorio95-portofolio/finance-digest/pull/6
  (squash `556a313`) · run https://github.com/teodorio95-portofolio/finance-digest/actions/runs/49137940057

## Before / after

| Control | Before | After | Threat closed |
| --- | --- | --- | --- |
| Action pinning | `@v7`, `@v10.2.0` tags | full SHA + `# vX.Y.Z` (verified with `gh api`) | tag hijack of a third-party action (CICD-SEC-3/8) |
| Token permissions | workflow-level `contents: write` | `permissions: {}`; `contents: write` only on the digest job | blast radius of a compromised step (CICD-SEC-2/5) |
| Secret scoping | repo secrets, reachable from any dispatched ref | env `prod`, deployment branch `main` only, no reviewers (scheduler stays unattended) | HashiCorp class: other ref → secrets (CICD-SEC-1/6) |
| Checkout credentials | token persisted in `.git/config` for the whole job | `persist-credentials: false`; token passed only to `git push` in `scripts/commit-data.sh` | npm-installed CLI / uv packages reusing a write token (CICD-SEC-3/6) |

zizmor 1.33.1 `--offline` (auditor persona): **20 → 1** (low: ad-hoc `npm i -g` of the
pinned Claude Code CLI version). actionlint: 0 → 0. `make test`: 39 passed.

## Residual risk / accepted limits

- Secrets were initially still repo-level at PR #6 merge time until moved into `prod`;
  the environment only gates environment secrets. **Update (`2026-12-13`):** secrets were
  moved into `prod` and repo-level copies deleted the same day (verified run `49140922797`,
  see `docs/journal/rollout-2026-12-13.md`).
- Claude CLI installed from npm without a lockfile (exact version pinned).
- The Claude steps still receive `CLAUDE_CODE_OAUTH_TOKEN` (needed); they no longer
  see the GitHub write token.
- Scheduler PAT (gh-workflow-scheduler Worker) can still dispatch on `main`; its scope
  must be verified in the GitHub UI.
