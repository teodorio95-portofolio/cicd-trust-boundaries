# cicd-trust-boundaries

> CI/CD trust-boundary hardening from a real audit: I audited every workflow in my own
> GitHub org after the 2026 TanStack and HashiCorp CI incidents, fixed what I found, and
> turned the fixes into a reusable gate so they cannot regress. CI bots, runners and AI
> coding agents are treated as one problem: non-human identities.

## Context

| Aspect | Detail |
| --- | --- |
| Motivating incidents | TanStack (May 2026, outside-in: PR → shared cache → release) · HashiCorp (Dec 2026: Vault workflow "targeted eight secrets", multi-repo exfiltration attributed to researchers Aikido/StepSecurity; HashiCorp confirmed HCP Terraform access in `HCSEC-2026-64`, updated 2026-12-11, link to CI activity unresolved; still under investigation as of 2026-12-13) |
| Scope audited | 20 repos / 13 workflows in `teodorio95-portofolio` (GitLab mirror workflow out of scope, see `DECISIONS.md`) |
| Result | 8 repos hardened (SHA pins, `permissions: {}`, env-scoped secrets, no persisted credentials), default-branch rulesets on 15 public repos |
| Frameworks | OWASP Top 10 CI/CD Security Risks, SLSA (limits only) |
| Key lesson | OIDC removes static secrets; it does not protect a compromised job at runtime — code in the job has the job's privileges |

## Trust boundaries

```mermaid
flowchart LR
  subgraph Untrusted
    F["Fork / PR (outside-in)"]
    B["Bot or agent with push (inside-out)"]
  end
  subgraph Controls
    G1["pull_request without secrets<br/>no shared cache in release"]
    G2["env prod, main only<br/>rulesets, narrow bot scope"]
    G3["SHA-pinned actions, permissions: {}<br/>zizmor + actionlint gate"]
  end
  P["Secrets / OIDC / registry publish"]
  F --> G1 --> G3 --> P
  B --> G2 --> G3 --> P
```

## Prerequisites

- `make`, [`uv`](https://docs.astral.sh/uv/) (runs zizmor via `uvx`), `actionlint`
- optional: `pre-commit`, `gh`

## Quick start

```bash
make help    # list targets
make lint    # zizmor + actionlint over this repo's workflows and templates
make test    # verify scenarios and offline policy tests
```

Use the gate in another repo: copy `templates/caller-workflow-lint.yml` to
`.github/workflows/workflow-lint.yml` and pin the `uses:` line to a commit SHA of this repo.

## Layout

| Path | What |
| --- | --- |
| `.github/workflows/workflow-lint.yml` | Reusable gate: zizmor + actionlint |
| `.github/workflows/test.yml` | CI workflow running `make test` |
| `.github/workflows/egress-demo.yml`, `docs/egress-demo.md` | Hosted `harden-runner` egress-block negative test (`workflow_dispatch`, no secrets) |
| `templates/` | Caller workflow and baseline `zizmor.yml` |
| `controls/` | One file per control: threat, GitHub + GitLab snippet, verification, limits |
| `scenarios/01-outside-in-pr-cache/` | TanStack-class inert `vulnerable/` vs `hardened/` PR/cache fixtures |
| `scenarios/02-inside-out-bot-push/` | HashiCorp-class inert `vulnerable/` vs `hardened/` bot-push fixtures, `CODEOWNERS`, ruleset JSON |
| `gitlab/` | GitLab CI parity examples (`01-mr-vs-release/`, `02-protected-release/`) and Free/Premium/Ultimate map |
| `oidc-policy-tests/` | Offline OIDC trust-policy tests, no live cloud |
| `docs/audit-2026-12-13.md` | Baseline org audit |
| `docs/journal/` | Per-repo before/after logs and rollout log |
| `docs/writeup/` | Blog post and LinkedIn post drafts |
| `DECISIONS.md` | ADRs |

> ⚠️ **Safety:** anything under `scenarios/*/vulnerable/` is an inert fixture for static
> checks — never copy it into `.github/workflows/` of a public repo. Hosted runs use only
> hardened paths and no real credentials. Incident facts are dated 2026-12-13; the
> HashiCorp investigation (HCSEC-2026-64) was still open on that date.
