# Control 02: Least-Privilege Token Permissions & Credential Hygiene

> **OWASP mapping:** `CICD-SEC-2` (Inadequate Identity and Access Management), `CICD-SEC-5` (Insufficient PBAC), `CICD-SEC-6` (Insufficient Credential Hygiene)
> **Scope note:** `mirror-to-gitlab` is out of scope. Evidence date-stamped `2026-12-13`.

## Threat

Granting write permissions (`contents: write`, `packages: write`, `id-token: write`) at the workflow level — or omitting `permissions:` on repositories with permissive defaults — gives every job and every step more access than it needs.

Separately, `actions/checkout` defaults to `persist-credentials: true`, writing `GITHUB_TOKEN` into `.git/config`. Any subsequent command, third-party package (`npm`, `uv`, build script), or uploaded workspace artifact can read and reuse that credential (`artipacked`), turning a single compromised dependency into repository write access.

**Portfolio audit evidence (`2026-12-13`):**
- Org default `GITHUB_TOKEN` was already `read` and unable to approve PRs across all 20 repos (`docs/audit-2026-12-13.md`).
- However, 4 digests, `termoalert-watch/image.yml`, and `termo-check.yml` declared write permissions at the workflow level or omitted `permissions:`, and 19 checkouts left `persist-credentials` at its default.
- Remediation: across all 8 hardened repos, workflows now set top-level `permissions: {}`, grant minimal job-level permissions with comments, set `persist-credentials: false`, and pass `GITHUB_TOKEN` only to the git push command (`docs/journal/finance-digest.md`, `docs/journal/rollout-2026-12-13.md`).

## GitHub Actions Control

1. Set top-level `permissions: {}` in every workflow.
2. Declare the minimum `permissions:` on each job with a short comment explaining why.
3. Set `persist-credentials: false` on `actions/checkout`. When a job must push commits, pass `GITHUB_TOKEN` only to the dedicated push step via an explicit per-command header rather than persisting it in `.git/config`.

```yaml
permissions: {}

jobs:
  publish:
    runs-on: ubuntu-latest
    permissions:
      contents: write # push generated data/ commit only
    steps:
      - uses: actions/checkout@<40-char-commit-sha> # v4.2.2
        with:
          persist-credentials: false

      - name: Generate output (no git write token in .git/config)
        run: ./scripts/generate.sh

      - name: Push data commit
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          auth=$(printf 'x-access-token:%s' "$GITHUB_TOKEN" | base64 -w0)
          git -c "http.https://github.com/.extraheader=AUTHORIZATION: basic ${auth}" push origin HEAD:main
```

## GitLab CI Equivalent

- Restrict `CI_JOB_TOKEN` using the **Job token permissions allowlist** so only explicitly listed projects can authenticate with it (**GitLab Free**).
- Separate untrusted lint/test/build jobs from publishing jobs; do not expose push tokens or deploy keys as global project variables when only one job needs them.
- Use `GIT_STRATEGY: none` in jobs that do not need a repository checkout, and avoid writing credentials to `.git/config` or cached workspaces.
- **Tier note:** `CI_JOB_TOKEN` allowlists and protected branches/variables are **GitLab Free**. Scoping deployment credentials to specific protected environments with deploy-role restrictions requires **GitLab Premium** (multiple approval rules require **GitLab Ultimate**).

```yaml
test:
  stage: test
  script:
    - pytest

publish:
  stage: deploy
  rules:
    - if: '$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH'
  environment:
    name: prod # Protected Environment (GitLab Premium)
  script:
    - ./scripts/publish.sh
```

## How to Verify

- Run `zizmor --offline` (`excessive-permissions`, `artipacked`) and `actionlint`.
- Verify repo/org default workflow permissions via `gh api`: `default_workflow_permissions: read`, `can_approve_pull_request_reviews: false`.
- Inspect `.git/config` during a test step after checkout to confirm no `http.https://github.com/.extraheader` line is present.

## What It Does NOT Protect Against

- **Compromise inside the privileged job/step:** code running inside a step that holds `contents: write` or a push token can still abuse that token at runtime.
- **Static PATs or custom secrets:** setting `permissions: {}` only restricts `GITHUB_TOKEN`; any PAT or API secret injected into the job still carries its own full scope.
- **Unrestricted branch triggers:** least-privilege permissions do not stop an unapproved branch from invoking the privileged job — pair with environment and branch scoping (`controls/03-environment-secret-scoping.md`).
