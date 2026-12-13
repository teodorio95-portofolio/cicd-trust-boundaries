# CI/CD Hardening Checklist (One-Page)

> Date-stamped `2026-12-13`. Applies to GitHub Actions (with GitLab CI notes; Premium-only features flagged). `mirror-to-gitlab` is out of scope.

## 1. Org & Repository Settings
- [ ] Enforce org-level **2FA** for all members.
- [ ] Set default `GITHUB_TOKEN` to **read** and disable **Allow GitHub Actions to create and approve pull requests**.
- [ ] Restrict **Allowed Actions** (GitHub-owned + verified creators + allowlist; avoid `all`).
- [ ] Enable branch ruleset on `main` (block force-push + deletion; require PR review + `CODEOWNERS` on `.github/workflows/`, invoked scripts, and `CODEOWNERS` itself in multi-author repos). *(GitLab: protected branches = Free; `CODEOWNERS` enforcement = **Premium**.)*
- [ ] Require fork PR approval (`first_time_contributors` minimum; `all_external_contributors` stricter).

## 2. Workflow YAML (PR Review)
- [ ] Pin every `uses:` action to a **full 40-char commit SHA** + `# vX.Y.Z`, verified against the tag via `gh api`. *(GitLab: pin `image:` by `@sha256:` digest and `include:` by commit SHA.)*
- [ ] Set top-level `permissions: {}` and declare minimal job-level `permissions:` with a comment.
- [ ] Set `persist-credentials: false` on every `actions/checkout`; pass `GITHUB_TOKEN` only to the push step if pushing.
- [ ] Verify every `curl`/`wget` binary download with `sha256sum -c`.
- [ ] Never check out fork PR code inside `pull_request_target` or `workflow_run`; never interpolate untrusted inputs or artifacts into shell commands.

## 3. Secrets, Environments & OIDC
- [ ] Store production/publish secrets in a dedicated **Environment** (e.g., `prod`) restricted to `main` (or release tags), and **delete repository-level copies**. *(GitLab: Protected Variables = Free; Protected Environments = **Premium**.)*
- [ ] On private repos using **GitHub Free** (no protected environments), add a job-level `if: github.ref == 'refs/heads/<default-branch>'` guard and document the residual risk.
- [ ] Prefer OIDC (`id-token: write` / GitLab `id_tokens:` with explicit `aud:`) over static cloud keys, binding trust policies to exact `aud`, `repo`, `environment`, and `ref`. **Remember:** OIDC removes static secrets but does not protect a compromised job at runtime.

## 4. Cache & Artifact Isolation
- [ ] Disable all caches in release/publish jobs: no BuildKit `cache-from`/`cache-to`, no `actions/cache`, no implicit `setup-*` cache. Build releases from committed lockfiles.
- [ ] *(GitLab)* Keep protected-branch cache isolation enabled (never `cache:unprotect: true` on release paths), set `cache: []` on release jobs, and separate MR vs release runners with **Protected Runners** (Free).
- [ ] Pass only schema-validated non-executable data (e.g., JSON) across `pull_request` -> `workflow_run`, verifying source workflow, head repo/SHA, and PR association.

## 5. Non-Human Identities (Bots, Schedulers & AI Agents)
- [ ] Prefer narrow **GitHub Apps** over PATs; if using a fine-grained PAT (e.g., scheduler Worker), verify in UI: selected repos only, minimum scopes (`actions: write` + `variables: read`, **no** `contents: write`), expiry set. *(GitLab: Project/Group Access Tokens are **Premium** on GitLab.com SaaS, Free on self-managed; Service Accounts = **Premium/Ultimate**.)*
- [ ] Isolate AI coding agent steps from repository write tokens (`persist-credentials: false`; agent sees only its model token; a separate deterministic push step stages explicit output paths only).

## 6. Verification Before Merge & Post-Deploy
- [ ] Run `zizmor --offline` and `actionlint`; resolve findings or document deliberate suppressions in `zizmor.yml`.
- [ ] Negative-test non-default branch dispatch against the protected environment.
- [ ] After secret migration or workflow changes, inspect **individual step conclusions** — not only overall run colour (`continue-on-error` can hide `401`/auth failures).
