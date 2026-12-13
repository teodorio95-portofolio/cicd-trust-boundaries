# Outside-in PR to release cache

The May 2026 TanStack compromise crossed two trust boundaries. An external PR
reached a privileged workflow. Its cache state then crossed into a later release
on `main` and gave code access to the release runner. The disabled
`vulnerable/pr-target.yml` fixture models the trigger for static analysis. It
contains no fork checkout, cache operation, or payload.
[TanStack incident postmortem](https://tanstack.com/blog/npm-supply-chain-compromise-postmortem)

```mermaid
flowchart LR
    A[External PR] --> B[Privileged pull_request_target run]
    B --> C[Historical shared default-branch cache write]
    C --> D[Later main release restores shared state]
    D --> E[Release runner and publishing identity exposed]
```

GitHub now grants read-only default-branch cache access to untrusted
`pull_request_target` runs and fork-PR `workflow_run` cascades when they use
that cache scope. Trigger policy and explicit cache modes also affect the
configuration. The write shown above is historical. The local test checks the
workflow fixtures and the linter's audit rules. It does not exercise GitHub's
hosted cache policy.
[Read-only Actions cache](https://github.blog/changelog/2026-06-26-read-only-actions-cache-for-untrusted-triggers/)
[Cache-mode documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#cache-mode)

## Hardened workflow examples

```mermaid
flowchart LR
    A[External PR] --> B[pull_request job with no repository permissions or secrets]
    B --> C[Single schema-checked JSON artifact]
    C --> D[workflow_run verifies producer, artifact, and current PR head]
    D --> E[Fixed PR comment]
    F[Push to protected main] --> G[Release build from lockfile with no shared cache]
```

- `hardened/pr-summary.yml` emits one small JSON file with a schema version,
  PR number, head repository ID, and head SHA. Its filename binds it to the
  producer's run attempt. The workflow consumes GitHub event data and does not
  check out the PR.
- `hardened/pr-comment.yml` checks the producer workflow ID and path, event,
  triggering repository, conclusion, and head metadata. It selects a unique
  size-bounded artifact from that run and attempt, downloads by ID with
  extraction disabled, and validates the data against the run and an open PR
  fetched from GitHub. The job has `actions: read` and `pull-requests: write`.
  It sends a fixed comment tied to the verified SHA and uses no fork checkout
  or shell script.
- `hardened/release.yml` builds the push to `main` from the npm lockfile. It
  disables automatic setup-node package-manager caching, declares no Actions
  cache step, and uses a fresh runner-local npm cache directory. This example
  assumes the target repository has an npm lockfile and `build` script and
  protects `main`. Publishing is outside the example.

## What the controls do not protect

A compromised maintainer, a malicious change merged into `main`, a compromised
runner or pinned action, and a malicious dependency already in the lockfile
remain in scope for separate controls. Schema and provenance checks bind the
comment to a run and a PR head. They cannot establish that the PR code is safe
or that tests passed. A PR can still change after the final API check, so the
comment names the verified commit.

## Local verification

Run from the repository root with `uvx`, `jq`, `actionlint`, and Bash installed.

```sh
bash scenarios/01-outside-in-pr-cache/tests/check.sh
```

The script requires `dangerous-triggers` on the inert fixture, then audits the
hardened workflows at the same medium-and-up threshold. zizmor 1.33.1 flags the
`workflow_run` trigger itself regardless of provenance and payload checks.
`tests/zizmor.yml` allows that single finding on the trigger line in the local
fixture test. The reusable repository gate keeps its no-suppressions policy.
[zizmor dangerous-triggers audit](https://docs.zizmor.sh/audits/#dangerous-triggers)

All examples stay under `scenarios/` and are outside the repository's active
`.github/workflows/` directory.
