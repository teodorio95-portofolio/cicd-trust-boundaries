# Control 01: Action Pinning & Third-Party Tool Verification

> **OWASP mapping:** `CICD-SEC-3` (Dependency Chain Abuse), `CICD-SEC-8` (Ungoverned Usage of 3rd Party Services), `CICD-SEC-9` (Improper Artifact Integrity Validation)
> **Scope note:** `mirror-to-gitlab` is out of scope. Evidence date-stamped `2026-12-13`.

## Threat

Pinning GitHub Actions to mutable tags (`@v4`, `@v7`, `@v10.2.0`) or branch names (`@main`) allows a compromised upstream maintainer or hijacked repository to move a tag to malicious code. Any workflow that runs that action immediately executes the tampered code with the job's secrets and token permissions.

The same supply-chain boundary applies to third-party binaries downloaded via `curl` without checksum verification and global CLI tools installed outside a lockfile.

**Portfolio audit evidence (`2026-12-13`):**
- Across `teodorio95-portofolio` (20 repos, 13 workflows), 40 actions across secret-bearing workflows were pinned by mutable tag rather than commit SHA — including a mail action receiving SMTP credentials and `docker/login-action` holding GHCR write access (`docs/audit-2026-12-13.md`).
- Org `allowed_actions` was set to `all`.
- `secure-ai-gateway/ci.yml` downloaded 3 CLIs (`kubeconform`, `yq`, `gitleaks`) via `curl` without checksum verification.
- Remediation: every `uses:` reference in the 8 hardened repos is now a full 40-character SHA resolved from its tag with `gh api` (re-checked on default branches 2026-12-13), and `sha256sum -c` checks were added in `secure-ai-gateway` PR #8 (`8eb32f1`) (`docs/journal/rollout-2026-12-13.md`).

## GitHub Actions Control

1. Pin every `uses:` reference to a **full 40-character commit SHA** with the version tag as a trailing comment (`# vX.Y.Z`), verified against the upstream tag via `gh api`.
2. Restrict org/repo **Allowed Actions** policy (GitHub-owned + verified creators + explicit allowlist) and consider enforcing SHA pinning at the org/repo level.
3. Verify any downloaded CLI binaries with `sha256sum -c` before execution.

```yaml
steps:
  - name: Checkout repository
    # Verify commit SHA against tag with: gh api repos/actions/checkout/git/ref/tags/v4.2.2
    uses: actions/checkout@<40-char-commit-sha> # v4.2.2
    with:
      persist-credentials: false

  - name: Install CLI binary (checksum-verified)
    run: |
      curl -fsSL -o /tmp/tool "<release-download-url>"
      echo "<expected-sha256>  /tmp/tool" | sha256sum -c -
      install -m 0755 /tmp/tool /usr/local/bin/tool
```

## GitLab CI Equivalent

- Pin job container `image:` references to immutable **digest pins** (`image: registry.example.com/org/tool@sha256:<digest>`) rather than mutable tags (`:latest`, `:3.12`).
- Pin `include:project` and CI/CD Components (`include:component`) to a full commit SHA (`ref: <40-char-commit-sha>`) instead of a branch or moving tag.
- Verify downloaded binaries with `sha256sum -c` in `before_script`/`script`.
- **Tier note:** Image digest pinning and SHA-pinned `include:` work on **GitLab Free**. Enforcing pinning org-wide via mandatory pipeline/scan execution policies requires **GitLab Ultimate**.

```yaml
lint:
  image: python@sha256:<64-char-image-digest>
  script:
    - echo "<expected-sha256>  /tmp/tool" | sha256sum -c -
```

## How to Verify

- Run `zizmor --offline` (`unpinned-uses` rule) and `actionlint` locally and in CI.
- Dereference annotated tags to commit SHAs with `gh api repos/<owner>/<repo>/git/ref/tags/<tag>` (and follow the tag object if `object.type == "tag"`).
- Check org/repo `allowed_actions` via `gh api`.
- Grep workflows for `curl`/`wget` to ensure every downloaded executable is verified with `sha256sum -c`.

## What It Does NOT Protect Against

- **Transitive runtime installs:** an action pinned by SHA can still run `npm install`, `pip install`, or download unverified binaries at runtime (e.g., `npm i -g` of a CLI outside a lockfile, noted as residual risk in the 4 portfolio digests).
- **Compromised commit at pin time:** pinning freezes a commit; it does not audit what the commit does.
- **Runtime privilege abuse:** once code executes inside a job, it shares the job's token permissions, environment secrets, and OIDC identity. Pair pinning with least-privilege permissions (`controls/02-least-privilege-permissions.md`) and secret scoping (`controls/03-environment-secret-scoping.md`).
