# Scenario 02: Inside-Out Bot Push to Secret-Bearing Workflows

> **Safety notice:** Files under `vulnerable/` are **inert fixtures** for static analysis only. **Never** copy them into `.github/workflows/` of a public repository.
> **Date-stamp:** `2026-12-13` · **Class:** HashiCorp inside-out bot/branch push (`CICD-SEC-1`, `CICD-SEC-2`, `CICD-SEC-5`, `CICD-SEC-6`)

## Motivating Incident (`2026-12-13`)

In the December 2026 HashiCorp incident, a Vault workflow "targeted eight secrets"; multi-repo exfiltration has been attributed to researchers (Aikido, StepSecurity). HashiCorp confirmed HCP Terraform access (`HCSEC-2026-64`, updated `2026-12-11`), but the link to CI activity is unresolved. **HashiCorp is still under investigation** as of `2026-12-13`.

Regardless of the final root cause, the trust-boundary failure mode is clear: when a compromised bot or automation token can push an arbitrary branch — and workflows triggered on any `push` can read repository-level secrets — branch-push access collapses into secret exfiltration without ever merging to `main`.

## Attack vs. Mitigated Flow

```mermaid
flowchart LR
  subgraph Attack["Attack path (vulnerable/)"]
    B1["Compromised bot PAT"] -->|"pushes unreviewed branch"| W1["push: any branch\npermissions: write-all"]
    W1 -->|"no environment gate"| S1["Repo-level secrets\n+ persisted .git/config creds"]
  end

  subgraph Mitigated["Mitigated path (hardened/)"]
    B2["Narrow GitHub App\n(repo-scoped, short-lived)"] -->|"cannot push main;\nruleset + CODEOWNERS"| PR["PR review required\n(no bypass)"]
    PR -->|"merged to main"| W2["push: main + ref guard\npermissions: {} / minimal job"]
    W2 -->|"env 'release' (main-only,\nrequired reviewer, no bypass)"| S2["Environment secrets\n(persist-credentials: false)"]
  end
```

## Files in This Scenario

- `vulnerable/release-on-any-push.yml` — inert fixture: triggers on `push` to any branch with `permissions: write-all`, default `persist-credentials: true`, and repo-level secrets.
- `vulnerable/bot-pat-push.yml` — inert fixture: static `BOT_PAT` persisted in `.git/config`, `permissions: write-all`, and unsafe shell interpolation of `workflow_dispatch` input.
- `hardened/release.yml` — secrets restricted to protected `release` environment (`main`-only deployment branch, required reviewer, no admin bypass), job-level `if: github.ref == 'refs/heads/main'` guard, top-level `permissions: {}` + minimal job-level `contents: read`, `persist-credentials: false`, SHA-pinned actions.
- `hardened/bot-app-sync.yml` — replaces static `BOT_PAT` with a narrow short-lived GitHub App token (`actions/create-github-app-token`, pinned by SHA), `persist-credentials: false`, and env-passed dispatch input (`./scripts/bot-sync.sh` is a placeholder path not included in this fixture repo). Use a **dedicated GitHub App installation** scoped only to the required repo(s): `repositories:` limits only the minted token, while `BOT_APP_PRIVATE_KEY` can mint tokens for any other repository where that App is installed.
- `hardened/CODEOWNERS` — requires security maintainer review on `.github/workflows/`, `/scripts/`, and `CODEOWNERS` itself (replace `@org/security-maintainers` with a **visible** organization team that has **explicit write access** to the repository).
- `hardened/ruleset-main.json` — GitHub repository ruleset for `main`: blocks deletion and force-push, requires PR review + Code Owner review + last-push approval, with `bypass_actors: []` (no admin bypass).

## How to Verify Locally

```bash
# Run this scenario's full check (zizmor, actionlint, and ruleset JSON assertions)
bash scenarios/02-inside-out-bot-push/tests/check.sh

# Or run all scenario tests from the repository root
make test
```

## What This Does NOT Protect Against

- **Runtime compromise inside an approved `main` job:** OIDC removes static cloud secrets and protected environments restrict *which ref* can reach secrets, **but neither protects a compromised job at runtime once code executes in an approved `main` job** — code running in that job shares the job's privileges, environment secrets, and OIDC tokens.
- **Malicious code or dependencies already merged to `main`:** rulesets and `CODEOWNERS` gate changes to workflows and scripts, not compromised transitive packages pulled at build time.
- **Private repos on GitHub Free:** GitHub Free private repos do not support protected environments or branch rulesets; the YAML `if: github.ref == 'refs/heads/main'` guard only stops the checked-in workflow and can be removed on another branch by anyone with push access.
- **Repository/org admin compromise:** `bypass_actors: []` prevents accidental bypass during normal git operations, but a compromised repo/org admin account can still edit or disable the ruleset and environment settings directly.
