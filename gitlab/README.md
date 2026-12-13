# GitLab CI Parity Examples

> Date-stamped `2026-12-13`. Parity examples mirroring `scenarios/01-outside-in-pr-cache/` and `scenarios/02-inside-out-bot-push/`. `mirror-to-gitlab` is out of scope.

## Examples

- `01-mr-vs-release/.gitlab-ci.yml` — Untrusted MR pipelines (non-protected runners, no protected variables, isolated per-MR cache keys, no `cache:unprotect`) vs. protected-tag release (protected runner, `cache: []`, explicit `id_tokens` audience, protected `release` environment).
- `02-protected-release/.gitlab-ci.yml` — Protected default-branch release (`$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH && $CI_COMMIT_REF_PROTECTED == "true"`), Protected + Masked variables, Protected Environment `release`, explicit `id_tokens` audience, and `CI_JOB_TOKEN` allowlist note.

## GitHub Actions to GitLab CI Control Parity

> Tier notes marked `(unverified)` were not checked against live GitLab pricing docs during this session.

| GitHub Actions control | GitLab CI equivalent | Tier |
| --- | --- | --- |
| Pin actions to 40-char commit SHA (`uses: owner/repo@<sha>`) | Pin `image:` by `@sha256:<digest>` and `include:project` / `include:component` by commit SHA | Free `(unverified)` |
| Org Allowed Actions policy / SHA-pin enforcement | Mandatory pipeline / scan execution policies enforcing pinned images & includes | Ultimate `(unverified)` |
| Top-level `permissions: {}` + minimal job-level `permissions:` | Restrict `CI_JOB_TOKEN` via project **Job token permissions allowlist**; split untrusted test jobs from deploy jobs | Free `(unverified)` |
| `persist-credentials: false` on checkout | `GIT_STRATEGY: none` when checkout is unnecessary; never store PATs in `.git/config` or global variables | Free `(unverified)` |
| Repository ruleset on `main` (block force-push/delete, require PR review) | **Protected branches** & **Protected tags** (restrict push/merge/tag creation roles) | Free `(unverified)` |
| `CODEOWNERS` required review on `.github/workflows/`, scripts, and `CODEOWNERS` | `CODEOWNERS` file + **Code Owner approval enforcement** on protected branches | Premium `(unverified)` (file viewing Free `(unverified)`) |
| Protected Environment (`release`, `main`-only, required reviewer, no bypass) | **Protected Environments** (restrict allowed deployers; multiple approval rules on Ultimate) | Premium `(unverified)` / Ultimate for multi-approval `(unverified)` |
| Environment-scoped secrets (never repo-level secrets on arbitrary refs) | **Protected + Masked CI/CD variables** scoped to environment; MR pipelines blocked from protected vars | Free for protected vars `(unverified)`; Premium for Protected Environments `(unverified)` |
| OIDC (`id-token: write`) with cloud trust policy on `aud`/`repo`/`env`/`ref` | `id_tokens:` with explicit `aud:`, cloud IAM trust policy checking `project_path`, `ref_protected`, `environment_protected`, `aud` | Free `(unverified)` |
| Disable release caches (`cache-from`/`cache-to`, `setup-*` cache) | `cache: []` on release jobs; never set `cache:unprotect: true`; separate MR vs release runners with **Protected Runners** | Free `(unverified)` |
| Narrow GitHub App installation token instead of static bot PAT | **Project/Group Access Tokens** (scoped role + expiry) or **Service Accounts** | Project/Group Access Tokens: Premium on GitLab.com SaaS, Free self-managed `(unverified)`; Service Accounts: Premium/Ultimate `(unverified)` |

## What This Does NOT Protect Against

- **Runtime compromise inside an approved protected job:** OIDC (`id_tokens`) removes static cloud secrets and Protected Environments / Protected Variables restrict *which ref* can reach secrets, **but neither protects a compromised job at runtime once code executes in an approved protected branch or tag job** — code running in that job shares the job's privileges, protected variables, and OIDC tokens.
- **Compromised code or dependencies already merged to the default branch or tagged:** branch/tag protection and `CODEOWNERS` gate workflow and script changes, not malicious transitive dependencies pulled from registries during a clean build.
- **Non-ephemeral self-hosted runners:** disabling GitLab cache (`cache: []`) does not isolate host-level Docker daemon caches, `/tmp`, or persistent volumes shared across jobs if the same runner host executes both untrusted and protected workloads.
- **Maintainer/Owner account compromise:** a compromised GitLab Maintainer or Owner can alter branch protection rules, protected environments, CI/CD variables, or runner tags directly.
