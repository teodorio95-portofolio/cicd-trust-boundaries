# cicd-trust-boundaries

> CI/CD trust-boundary hardening from a real audit: I audited every workflow in my own
> GitHub org after the 2026 TanStack and HashiCorp CI incidents, fixed what I found, and
> turned the fixes into a reusable gate so they cannot regress. CI bots, runners and AI
> coding agents are treated as one problem: non-human identities.

## Context

| Aspect | Detail |
| --- | --- |
| Motivating incidents | TanStack (May 2026, outside-in: PR → shared cache → release) · HashiCorp (Dec 2026, inside-out: bot branch push → CI secrets; still under investigation as of 2026-12-13) |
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
```

Use the gate in another repo: copy `templates/caller-workflow-lint.yml` to
`.github/workflows/workflow-lint.yml` and pin the `uses:` line to a commit SHA of this repo.

## Layout

| Path | What |
| --- | --- |
| `.github/workflows/workflow-lint.yml` | Reusable gate: zizmor + actionlint |
| `templates/` | Caller workflow and baseline `zizmor.yml` |
| `controls/` | One file per control: threat, GitHub + GitLab snippet, verification, limits |
| `docs/audit-2026-12-13.md` | Baseline org audit |
| `docs/journal/` | Per-repo before/after logs |
| `DECISIONS.md` | ADRs |
| `scenarios/`, `gitlab/` | Planned: inert vulnerable-vs-hardened pairs, GitLab CI parity |

> ⚠️ **Safety:** anything under `scenarios/*/vulnerable/` is an inert fixture for static
> checks — never copy it into `.github/workflows/` of a public repo. Hosted runs use only
> hardened paths and no real credentials. Incident facts are dated 2026-12-13; the
> HashiCorp investigation (HCSEC-2026-64) was still open on that date.
