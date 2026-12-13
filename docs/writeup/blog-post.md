# I Audited My Own GitHub Org After TanStack and HashiCorp

*Date-stamped: 2026-12-13*

Reading CI/CD incident reports is easy. Treating your own repositories as if they are immune is even easier — especially in a single-owner portfolio organization where "nobody else has push access."

Two 2026 CI/CD incident classes made me stop assuming and run an actual audit on my own org (`teodorio95-portofolio`):

- **Outside-in PR/cache (TanStack class, May 2026):** untrusted pull-request or cache state crossing into a privileged release job and abusing runtime credentials (including OIDC). GitHub now gives `pull_request_target` and `workflow_run` read-only access to the default-branch cache, so we model that specific trigger path as history, while same-branch and multi-job cache sharing remains a real risk.
- **Inside-out bot/branch push (HashiCorp class, December 2026, status as of `2026-12-13`):** a Vault workflow "targeted eight secrets"; multi-repo exfiltration has been attributed to researchers (Aikido, StepSecurity); HashiCorp confirmed HCP Terraform access (`HCSEC-2026-64`, updated `2026-12-11`), though the link to CI activity is unresolved and HashiCorp is still under investigation.

I did not want to build another vulnerable-by-design "goat" repository. Instead, I audited every repository in my own GitHub organization, fixed what was broken, built a reusable CI gate so the issues cannot regress, and packaged the before/after evidence, inert attack-vs-hardened fixtures, and GitLab CI parity examples into `cicd-trust-boundaries`.

## What the Baseline Audit Found

On `2026-12-13`, I audited all **20 repositories** and **13 workflows** in `teodorio95-portofolio` using `zizmor 1.33.1` (`--offline --persona auditor`), `actionlint`, and `gh api` for org and repository settings (`mirror-to-gitlab.yml` was explicitly kept out of scope per `DECISIONS.md` ADR-001).

The good news first: my org default `GITHUB_TOKEN` was already `read` and unable to approve pull requests across all 20 repositories, and no fork-PR execution path into secrets existed anywhere. `secure-ai-gateway/ci.yml` was the cleanest workflow in the org (already SHA-pinned, `contents: read`, no secrets).

The uncomfortable findings:

1. **40 actions pinned by mutable tag** instead of full 40-character commit SHAs across secret-bearing workflows — including a mail action receiving SMTP credentials and `docker/login-action` with GHCR write access. Org `allowed_actions` was still set to `all`.
2. **Zero GitHub Environments and zero branch rulesets on `main`.** Four digest repositories and `termoalert-watch/image.yml` exposed repository-level secrets to any dispatchable ref — the exact structural flaw behind inside-out branch-push attacks.
3. **Workflow-level write permissions and persisted checkout credentials.** Four digests, `termoalert-watch/image.yml`, and `termo-check.yml` declared write permissions at the workflow level (or omitted `permissions:` altogether), and **19 checkouts** left `persist-credentials` at its default `true`, writing `GITHUB_TOKEN` into `.git/config`.
4. **Shared release cache.** In `planificator-nunta/ci.yml`, the release `image` job reused BuildKit `type=gha` cache written by the `smoke` job.
5. **Unverified binary downloads and org hygiene.** `secure-ai-gateway/ci.yml` downloaded three CLIs (`kubeconform`, `yq`, `gitleaks`) via `curl` without checksums, and org-level 2FA enforcement was turned off (single member, zero cost to enable).

## One Non-Human-Identity Boundary

What stood out most during remediation was how cleanly CI bots, runners, and AI coding agents collapse into **one non-human-identity problem**: untrusted input, isolated execution, and scoped short-lived credentials.

In my org, there is only one human owner, so the two identities that actually matter are my owner account and the `gh-workflow-scheduler` Worker fine-grained PAT (`actions: write` on selected repositories). Inside the digest workflows, Claude Code CLI steps were running in the same workspace where `actions/checkout` had persisted a `contents: write` `GITHUB_TOKEN` into `.git/config`. That meant an AI CLI consuming external web content shared a workspace credential with repository write access.

```mermaid
flowchart LR
  subgraph Untrusted["Untrusted / External Input"]
    U1["External PR or shared build cache"]
    U2["Compromised bot PAT or AI agent prompt"]
  end

  subgraph Boundary["Trust Boundary Controls"]
    C1["No release cache + SHA-pinned actions"]
    C2["Protected env 'prod'/'release' (main only) + rulesets"]
    C3["permissions: {} + persist-credentials: false"]
  end

  subgraph Privileged["Privileged Targets"]
    P1["Environment secrets / OIDC / GHCR / main push"]
  end

  U1 --> C1 --> C3 --> P1
  U2 --> C2 --> C3 --> P1
```

Separating those boundaries in the `finance-digest` pilot (PR #6, squash `556a313`, verified by dispatched run `49137940057`) took `zizmor --offline` (auditor persona) from **20 findings down to 1** (low: ad-hoc `npm i -g` of the pinned Claude Code CLI version). Claude steps still receive `CLAUDE_CODE_OAUTH_TOKEN` because they need it to run, but they no longer see the GitHub write token — `persist-credentials: false` keeps `.git/config` clean, and `GITHUB_TOKEN` is passed only to `git push` inside `scripts/commit-data.sh`.

## Rolling Out Hardening Across 8 Repos — and Two Real Catches

Using the `finance-digest` pilot as the pattern, I hardened **8 repositories** on `2026-12-13`: `finance-digest`, `ai-trends-digest`, `romania-stats-digest`, `residential-digest`, `planificator-nunta`, `secure-ai-gateway`, `termoalert`, and `termoalert-watch`. Every pinned action SHA was re-verified against its tag using `gh api`.

- **Org/repo settings:** enabled the `protect-default-branch` ruleset (blocking force-push and deletion) on all **15 public repositories**, created a `prod` environment (`main`-only deployment branch, no required reviewers so unattended scheduled runs continue) on the **3 public digests**, moved secrets into `prod`, and deleted the repository-level copies.
- **Release cache and checksums:** removed BuildKit `type=gha` cache reuse from the release `image` build in `planificator-nunta` (PR #5, `600b69a`, push run `49138821829` green), and added `sha256sum -c` checks for `kubeconform`, `yq`, and `gitleaks` in `secure-ai-gateway` (PR #8, `8eb32f1`).
- **Reusable CI gate in all 8 repos:** built a single reusable `workflow-lint` gate (`zizmor 1.33.1` at `--min-severity medium --no-config --no-ignores` plus `actionlint 1.7.12`, per ADR-002 and ADR-005) and called it from all 8 hardened repositories pinned to commit `ba7b375`.

Two moments proved why verification and gates matter more than checklists:

1. **The gate caught a real bug before merge.** When rolling out `workflow-lint` to `planificator-nunta` (PR #6), `zizmor` flagged a **high-severity `cache-poisoning`** finding: the `check` job used `setup-node` with `cache: npm` inside a workflow that also publishes on tags. Because the gate runs with `--no-ignores`, there was no shortcut to silence it — we fixed it in the same PR by setting `package-manager-cache: false`.
2. **Green runs can hide broken credentials.** After migrating secrets into `prod` on the 3 public digests, the first pasted OAuth token was invalid (`401`), and `continue-on-error` hid the failure behind an overall green run. Checking individual step conclusions caught it immediately; after updating the secret, run `49140922797` verified both Claude steps green.

## What Hardening Does NOT Solve

Being honest about limits is the difference between security engineering and compliance theater:

- **OIDC is not a runtime sandbox.** OIDC removes static long-lived cloud secrets, **but does not protect a compromised job at runtime; code running in the job shares the job's privileges.** The same applies to protected environments: once malicious code runs in an approved `main` job, environment scoping cannot stop it from reading `prod` secrets.
- **GitHub Free private repo limits.** Private repositories on GitHub Free (`residential-digest`, `termoalert`, `termoalert-watch`) do not have protected environments or branch rulesets. A job-level `if: github.ref == 'refs/heads/main'` (or default-branch) guard stops the checked-in workflow, but anyone who can push a modified workflow to another branch can remove the guard and still read repo-level secrets.
- **Remaining tracked items.** Exact-pinned `npm i -g` installs of Claude CLI outside a lockfile remain a low residual risk in the 4 digests, and verifying the `gh-workflow-scheduler` Worker PAT scope in the GitHub UI (`actions: write` + `variables: read`, expiry set, no `contents: write`) is an owner-only manual check.

Because most enterprise and fintech teams run GitLab CI rather than GitHub Actions, the repository also maps every control to its GitLab CI equivalent (`gitlab/01-mr-vs-release/` and `gitlab/02-protected-release/`), flagging tier differences such as Protected Environments requiring GitLab Premium.

The real takeaway from this audit was simple: if you run scheduled workflows, bots, or AI coding agents in CI, treat every non-human identity as an untrusted-input boundary — and wire a static gate that fails closed before you forget.
