# Control 05: Non-Human Identities (Bots, Schedulers, CI Runners & AI Coding Agents)

> **OWASP mapping:** `CICD-SEC-2` (Inadequate Identity and Access Management), `CICD-SEC-5` (Insufficient PBAC), `CICD-SEC-6` (Insufficient Credential Hygiene), `CICD-SEC-8` (Ungoverned Usage of 3rd Party Services)
> **Scope note:** `mirror-to-gitlab` is out of scope. Evidence and incident status date-stamped `2026-12-13`.

## Threat

CI bots, external schedulers, runner jobs, and AI coding agents are instances of the same security problem: **non-human identities** that consume potentially untrusted input (PRs, web content, feeds, prompts, third-party packages) while holding credentials to mutate code, dispatch workflows, or call cloud APIs.

An over-privileged bot PAT turns a single bot compromise into org-wide branch-push and secret access. In the December 2026 HashiCorp incident (date-stamped `2026-12-13`), a Vault workflow "targeted eight secrets"; multi-repo exfiltration has been attributed to researchers (Aikido, StepSecurity), and HashiCorp confirmed HCP Terraform access (`HCSEC-2026-64`, updated `2026-12-11`), while the link to CI activity remains unresolved and HashiCorp is still under investigation.

Inside a workflow, running an AI coding agent in the same workspace where `.git/config` holds a persisted write token merges two trust boundaries: prompt injection or a compromised CLI dependency gains repository write access.

**Portfolio audit evidence (`2026-12-13`):**
- `teodorio95-portofolio` has 1 member (owner) across all 20 repos, so the owner account and the `gh-workflow-scheduler` Worker fine-grained PAT (`actions: write` on selected repos) are the two identities that matter (`docs/audit-2026-12-13.md`).
- Org 2FA requirement was `off` (single member, zero cost to enable).
- In the digest repos, Claude Code CLI steps previously ran while `actions/checkout` left `GITHUB_TOKEN` (`contents: write`) persisted in `.git/config`. After hardening (`finance-digest` PR #6, `556a313`, and sibling digests), Claude steps still receive `CLAUDE_CODE_OAUTH_TOKEN` (required) but no longer see the GitHub write token (`docs/journal/finance-digest.md`).
- Owner-only manual check still tracked: verify the `gh-workflow-scheduler` Worker PAT in the GitHub UI (only `actions: write` + `variables: read`, selected repos, expiry set, **no** `contents: write`).

## GitHub Actions Control

1. **Prefer narrow GitHub Apps** (installed only on required repos, minting short-lived installation tokens) over user PATs. Where a fine-grained PAT is unavoidable (such as an external scheduler Worker), scope it to selected repos, minimum permissions (`actions: write` + `variables: read`, no `contents: write`), and a bounded expiry.
2. **Enforce org-level 2FA** for all human owners and maintainers.
3. **Separate AI agent execution from repo write credentials:** use `persist-credentials: false`, pass only the agent's model token to the agent step, and pass `GITHUB_TOKEN` (`contents: write`) only to a deterministic commit/push step that stages explicit output paths (e.g., `data/`).
4. **Use OIDC (`id-token: write`)** instead of static cloud credentials where supported — noting clearly that **OIDC removes static secrets, but does not protect a compromised job at runtime; code in the job shares the job's privileges.**

```yaml
jobs:
  digest:
    runs-on: ubuntu-latest
    environment: prod
    permissions:
      contents: write # used only in the final commit/push step
    steps:
      - uses: actions/checkout@<40-char-commit-sha> # v4.2.2
        with:
          persist-credentials: false

      - name: Run AI agent step (no GitHub write token)
        env:
          CLAUDE_CODE_OAUTH_TOKEN: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}
        run: ./scripts/run-agent.sh

      - name: Commit and push data/ only
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: ./scripts/commit-data.sh
```

## GitLab CI Equivalent

- Replace personal user PATs with **Project Access Tokens** or **Group Access Tokens** (note: on GitLab.com SaaS, Project/Group Access Tokens require **GitLab Premium**; available on self-managed Free) with minimum role, narrow scopes, and expiry, or **Service Accounts** (**GitLab Premium/Ultimate**).
- Scope `CI_JOB_TOKEN` with the project allowlist (**GitLab Free**).
- Use `id_tokens:` with an explicit `aud:` for short-lived cloud auth (**GitLab Free**).
- Separate AI/automation jobs from deployment/push jobs and gate privileged jobs with **Protected Environments** (**GitLab Premium**).

```yaml
agent_generate:
  stage: build
  script:
    - ./scripts/run-agent.sh # receives only agent API token
  artifacts:
    paths:
      - data/

publish_data:
  stage: deploy
  needs: [agent_generate]
  environment:
    name: prod # Protected Environment (GitLab Premium)
  script:
    - ./scripts/commit-data.sh # scoped push token available only here
```

## How to Verify

- Audit every bot/scheduler token in the GitHub UI: confirm selected repos, minimal permissions (no `contents: write` on dispatch-only bots), and expiry date.
- Check org 2FA requirement via `gh api /orgs/<org>` (`two_factor_requirement_enabled: true`).
- Run `zizmor --offline` (`artipacked`, `excessive-permissions`) and verify by workflow review that agent steps have neither `.git/config` credentials nor cloud deploy tokens in `env:`.
- Confirm the push script stages only explicit output paths (not `git add -A`) so an agent cannot modify `.github/workflows/` or scripts and have them committed.

## What It Does NOT Protect Against

- **Content poisoning within allowed paths:** if an AI agent is prompt-injected via untrusted web/feed input, credential separation stops it from pushing directly or modifying workflows, but does not stop it from writing bad content into `data/`.
- **Abuse of the agent's own token:** a compromised dependency inside the agent step still has access to `CLAUDE_CODE_OAUTH_TOKEN` during that step.
- **Runtime abuse of short-lived tokens:** OIDC tokens and GitHub App installation tokens are short-lived, not sandboxed — compromised code inside the same job can still use them while the job runs.
- **Authorized dispatch abuse:** a compromised scheduler PAT with `actions: write` can still trigger `workflow_dispatch` on `main` (keep `workflow_dispatch` inputs non-executable and bounded).
