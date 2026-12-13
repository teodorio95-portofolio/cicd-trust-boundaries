# Control 04: Cache & Artifact Isolation

> **OWASP mapping:** `CICD-SEC-4` (Poisoned Pipeline Execution), `CICD-SEC-9` (Improper Artifact Integrity Validation)
> **Scope note:** `mirror-to-gitlab` is out of scope. Evidence date-stamped `2026-12-13`.

## Threat

Shared build caches (GitHub Actions cache, BuildKit `type=gha`, implicit `setup-*` caches) and unvalidated workflow artifacts can bridge untrusted inputs into privileged build or release jobs.

In the TanStack incident class (May 2026 — outside-in PR/cache leading to OIDC runtime abuse), an attacker poisons a cache or passes untrusted PR state into a privileged release workflow, executing attacker-controlled code with the release job's privileges. Even when static publish tokens are replaced by OIDC, **OIDC removes static secrets but does not protect a compromised job at runtime; code in the job shares the job's privileges.**

**Platform note (`2026-12-13`):** GitHub now restricts `pull_request_target` and `workflow_run` to read-only access to the default-branch cache, closing the direct cross-branch cache-poisoning vector on those triggers. However, same-branch or multi-job cache sharing (e.g., a test/smoke job writing a BuildKit cache later consumed by a release image build) still crosses a trust boundary and must be eliminated.

**Portfolio audit evidence (`2026-12-13`):**
- No fork-PR execution path into secrets was found across the 20 audited repos (`docs/audit-2026-12-13.md`).
- `planificator-nunta/ci.yml` had a Medium finding: the release `image` job reused BuildKit `type=gha` cache written by the `smoke` job. (The initial audit judged zizmor's `setup-node` `cache-poisoning` flag a false positive because the job triggered on `pull_request`, not `pull_request_target`; the later reusable gate rollout flagged it high because the same workflow publishes on tags, and PR #6 fixed it with `package-manager-cache: false`.)
- Remediation: removed `cache-from`/`cache-to` from the release image build in `planificator-nunta` PR #5 (`600b69a`), verified by green PR CI and push run `49138821829` publishing the image (`docs/journal/rollout-2026-12-13.md`).

## GitHub Actions Control

1. **Disable all caches in release/publish jobs:** remove `cache-from`/`cache-to` on `docker/build-push-action`, omit `actions/cache`, and disable implicit `cache:` inputs on `actions/setup-*`. Build releases cleanly from committed lockfiles.
2. **Never check out fork PR code** inside `pull_request_target` or `workflow_run`.
3. When a privileged `workflow_run` consumer must comment on a PR using results from an unprivileged `pull_request` job:
   - Pass only non-executable, schema-validated data (e.g., JSON) via artifact.
   - Verify source workflow name, head repository/SHA, and PR association before acting.
   - Grant the consumer only artifact-read and `pull-requests: write`; never interpolate artifact fields into shell commands.

```yaml
jobs:
  release-image:
    runs-on: ubuntu-latest
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@<40-char-commit-sha> # v4.2.2
        with:
          persist-credentials: false

      - name: Build and push release image (no shared cache)
        uses: docker/build-push-action@<40-char-commit-sha> # v6.10.0
        with:
          context: .
          push: true
          # Intentionally no cache-from / cache-to: build cleanly from lockfile
          tags: ghcr.io/example/app:latest
```

## GitLab CI Equivalent

- Keep **protected-branch cache isolation** enabled: never set `cache:unprotect: true` on jobs that feed protected branches or releases (**GitLab Free**).
- Disable cache completely (`cache: []`) in release/publish jobs and build from lockfiles.
- Separate untrusted merge-request runners from release runners using **Protected Runners** (**GitLab Free**) so MR jobs cannot poison host-level Docker layer caches or shared runner volumes.
- Do not consume executable artifacts from untrusted MR jobs in protected release pipelines via `needs:artifacts`.

```yaml
release_image:
  stage: release
  cache: [] # Disable all cache inheritance in release builds
  tags:
    - protected-release-runner # Protected Runner (GitLab Free)
  rules:
    - if: '$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH'
  script:
    - docker build --no-cache -t "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA" .
    - docker push "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA"
```

## How to Verify

- Run `zizmor --offline` (`cache-poisoning`, `dangerous-triggers`, `template-injection`) and `actionlint`.
- Inspect every release/publish job to confirm no `cache-from`/`cache-to`, no `actions/cache`, and no `setup-*` `cache:` input is configured.
- For `workflow_run` consumers, verify artifact parsing uses JSON/schema validation (e.g., `jq` with env vars, not `${{ ... }}` shell interpolation) and checks `github.event.workflow_run.head_repository.full_name` and `head_sha`.

## What It Does NOT Protect Against

- **Poisoned upstream dependencies or base images:** disabling cache forces a clean rebuild from the lockfile, but will still pull a compromised package if the lockfile or base image digest itself is malicious.
- **Non-ephemeral self-hosted runners:** disabling GitHub/GitLab cache does not isolate host-level Docker daemon caches, `/tmp`, or persistent disks shared across jobs on the same runner.
- **Malicious code already merged to `main`:** cache isolation stops untrusted-to-trusted poisoning, not code already accepted onto the release branch.
