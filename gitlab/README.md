# GitLab CI Parity Examples

> Date-stamped `2026-12-13`. Parity examples mirroring `scenarios/01-outside-in-pr-cache/` and `scenarios/02-inside-out-bot-push/`. `mirror-to-gitlab` is out of scope.

## Examples

- `01-mr-vs-release/.gitlab-ci.yml` — Untrusted MR pipelines (non-protected runners, no protected variables with GitLab 18.1's "Allow merge request pipelines to access protected variables and runners" disabled, per-MR cache key `CI_MERGE_REQUEST_ID`, no `cache:unprotect`) vs. protected-tag release (secret-free `verify_tag_ancestry` check via `git merge-base --is-ancestor` before credentials are injected, protected runner, `cache: []`, explicit `id_tokens` audience, protected `release` environment).
- `02-protected-release/.gitlab-ci.yml` — Protected default-branch release (`$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH && $CI_COMMIT_REF_PROTECTED == "true"`), Protected + Masked variables, Protected Environment `release`, explicit `id_tokens` audience (AWS STS condition keys consistent with `oidc-policy-tests/README.md`), and `CI_JOB_TOKEN` **CI/CD job token allowlist** inbound allowlist note.

## GitHub Actions to GitLab CI Control Parity

> Tier notes marked `(unverified)` were not checked against live GitLab pricing docs during this session.

| GitHub Actions control | GitLab CI equivalent | Tier |
| --- | --- | --- |
| Pin actions to 40-char commit SHA (`uses: owner/repo@<sha>`) | Pin `image:` by `@sha256:<digest>` and `include:project` / `include:component` by commit SHA | Free `(unverified)` |
| Org Allowed Actions policy / SHA-pin enforcement | Mandatory pipeline / scan execution policies enforcing pinned images & includes | Ultimate `(unverified)` |
| Top-level `permissions: {}` + minimal job-level `permissions:` | Configure **CI/CD job token allowlist** (Settings -> CI/CD -> Job token permissions) to control **inbound** cross-project `CI_JOB_TOKEN` access (distinct from per-job permission maps; public/internal resources may stay reachable regardless); split untrusted test jobs from deploy jobs | Free |
| `persist-credentials: false` on checkout | `GIT_STRATEGY: none` when checkout is unnecessary; never store PATs in `.git/config` or global variables | Free `(unverified)` |
| Repository ruleset on `main` (block force-push/delete, require PR review) | **Protected branches** & **Protected tags** (plus `git merge-base --is-ancestor` check on tag releases so a protected tag cannot bypass default-branch history) | Free `(unverified)` |
| `CODEOWNERS` required review on `.github/workflows/`, scripts, and `CODEOWNERS` | `CODEOWNERS` file + **Code Owner approval enforcement** on protected branches | Premium `(unverified)` (file viewing Free `(unverified)`) |
| Protected Environment (`release`, `main`-only, required reviewer, no bypass) | **Protected Environments** & **Deployment approvals (including multiple approval rules)** | Premium / Ultimate |
| Environment-scoped secrets (never repo-level secrets on arbitrary refs) | **Protected + Masked CI/CD variables** scoped to environment; disable GitLab 18.1+ "Allow merge request pipelines to access protected variables and runners" | Free for protected vars; Premium / Ultimate for Protected Environments |
| OIDC (`id-token: write`) with cloud trust policy on `aud`/`repo`/`env`/`ref` | `id_tokens:` with explicit `aud:`; in AWS STS for GitLab.com bind `aud`, exact `sub`, and (where supported) `project_id` / `ref_protected` — AWS STS does not map `project_path` or `environment_protected` as IAM condition keys (enforce environment protection in GitLab; see `oidc-policy-tests/README.md`) | Free |
| Disable release caches (`cache-from`/`cache-to`, `setup-*` cache) | `cache: []` on release jobs; never set `cache:unprotect: true`; use `CI_MERGE_REQUEST_ID` for MR cache keys; separate MR vs release runners with **Protected Runners** (tags only select runners; disable MR access to protected resources) | Free |
| Narrow GitHub App installation token instead of static bot PAT | **Project/Group Access Tokens** (scoped role + expiry) or **Service Accounts** | Project/Group Access Tokens: Premium on GitLab.com SaaS, Free self-managed `(unverified)`; Service Accounts: Free (since GitLab 18.11, with limits) / Premium / Ultimate |

## What This Does NOT Protect Against

- **Runtime compromise inside an approved protected job:** OIDC (`id_tokens`) removes static cloud secrets and Protected Environments / Protected Variables restrict *which ref* can reach secrets, **but neither protects a compromised job at runtime once code executes in an approved protected branch or tag job** — code running in that job shares the job's privileges, protected variables, and OIDC tokens.
- **Compromised code or dependencies already merged to the default branch or tagged:** branch/tag protection and `CODEOWNERS` gate workflow and script changes, not malicious transitive dependencies pulled from registries during a clean build.
- **Non-ephemeral self-hosted runners:** disabling GitLab cache (`cache: []`) does not isolate host-level Docker daemon caches, `/tmp`, or persistent volumes shared across jobs if the same runner host executes both untrusted and protected workloads.
- **Maintainer/Owner account compromise:** a compromised GitLab Maintainer or Owner can alter branch protection rules, protected environments, CI/CD variables, or runner tags directly.
