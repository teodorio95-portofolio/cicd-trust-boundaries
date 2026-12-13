# Control 03: Environment & Branch Secret Scoping

> **OWASP mapping:** `CICD-SEC-1` (Insufficient Flow Control Mechanisms), `CICD-SEC-6` (Insufficient Credential Hygiene)
> **Scope note:** `mirror-to-gitlab` is out of scope. Evidence and incident status date-stamped `2026-12-13`.

## Threat

Repository-level secrets are available to every workflow run on every branch or dispatchable ref. In an inside-out compromise, any identity that can push a branch or dispatch a workflow on an unreviewed ref can exfiltrate repository-level secrets without ever merging to `main`.

**Motivating incident (date-stamped `2026-12-13`):**
In the December 2026 HashiCorp CI incident, a Vault workflow "targeted eight secrets"; multi-repo exfiltration has been attributed to researchers (Aikido, StepSecurity). HashiCorp confirmed HCP Terraform access (`HCSEC-2026-64`, updated `2026-12-11`), but the link to CI activity is unresolved and HashiCorp is still under investigation. Regardless of final root cause, the architectural lesson holds: secrets reachable from arbitrary branches turn branch-push access into secret access.

**Portfolio audit evidence (`2026-12-13`):**
- Zero GitHub Environments and zero branch protection rulesets existed across `teodorio95-portofolio` (`docs/audit-2026-12-13.md`).
- Four digests and `termoalert-watch/image.yml` exposed repo-level secrets to any dispatchable ref.
- Remediation (`docs/journal/rollout-2026-12-13.md`):
  - Enabled `protect-default-branch` ruleset (block force-push + deletion) on all 15 public repos.
  - Created environment `prod` (deployment branch `main` only, no required reviewers so unattended scheduled runs continue) on the 3 public digests (`finance-digest`, `ai-trends-digest`, `romania-stats-digest`), moved secrets into `prod`, and deleted repo-level copies (verified by run `49140922797`).
  - On the 3 private repos on GitHub Free (`residential-digest`, `termoalert`, `termoalert-watch`), where protected environments and branch rulesets are unavailable, added job-level `if: github.ref == 'refs/heads/<default-branch>'` guards and documented the limitation.

## GitHub Actions Control

1. Move production and publishing secrets from **Repository secrets** into a dedicated **Environment** (e.g., `prod`) and **delete the repository-level copies** once verified.
2. Configure the environment's deployment branch policy to `main` only (or exact release tag patterns). Add required reviewers for human-gated deploys; omit reviewers only when unattended scheduled runs require it.
3. Protect `main` with a repository ruleset (block force-push and deletion; require PR review and `CODEOWNERS` on `.github/workflows/`, invoked scripts, and `CODEOWNERS` itself in multi-contributor repos).
4. On private repos using GitHub Free (no protected environments), add a job-level ref guard as defense-in-depth and explicitly track the residual risk.
5. Where cloud federation is used, replace static cloud keys with OIDC (`id-token: write`) and bind the cloud trust policy to exact `aud`, `repository`, `environment`, and `ref` claims. **OIDC removes static secrets, but does not protect a compromised job at runtime; code in the job shares the job's privileges.**

```yaml
jobs:
  digest:
    runs-on: ubuntu-latest
    environment: prod # deployment branch policy: main only
    if: github.ref == 'refs/heads/main'
    permissions:
      contents: write
    steps:
      - name: Run with environment-scoped secret
        env:
          API_TOKEN: ${{ secrets.PROD_API_TOKEN }}
        run: ./scripts/run.sh
```

## GitLab CI Equivalent

- Mark sensitive CI/CD variables as **Protected** (only injected on protected branches/tags) and **Masked** (**GitLab Free**).
- Protect the default/release branch and ensure merge request pipelines cannot access protected variables or protected runners (**GitLab Free**).
- Use **Protected Environments** (**GitLab Premium**; multiple approval rules require **GitLab Ultimate**) to restrict which roles/users can deploy to production and to scope environment-specific variables.
- Enforce `CODEOWNERS` approval on `.gitlab-ci.yml` and helper scripts (**GitLab Premium** for enforcement; file itself is Free).
- For cloud federation, use `id_tokens:` with an explicit `aud:` (**GitLab Free**) and validate `project_path`, `ref_protected`, `environment_protected`, and `aud` in the cloud trust policy.

```yaml
deploy_prod:
  stage: deploy
  rules:
    - if: '$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH'
  environment:
    name: prod # Protected Environment (GitLab Premium)
  id_tokens:
    CLOUD_OIDC_TOKEN:
      aud: https://sts.example.com
  script:
    - ./scripts/deploy.sh
```

## How to Verify

- Run `zizmor --offline` (`secrets-outside-env` on public repos).
- Check via `gh api` that:
  - Repository secrets list is empty for migrated keys and Environment secrets exist in `prod`.
  - Environment deployment branch policy restricts to `main`.
  - Branch ruleset `protect-default-branch` is active on `main`.
- Negative test: dispatch or run the workflow on a non-default branch and verify the environment rejects it before secrets are injected.
- **Operational check (learned `2026-12-13`):** when verifying after secret migration, inspect **individual step conclusions**, not only the overall run colour — a pasted invalid OAuth token (`401`) was initially masked by `continue-on-error` before being caught and fixed (`docs/journal/rollout-2026-12-13.md`).

## What It Does NOT Protect Against

- **Private repos on GitHub Free:** a YAML `if: github.ref == 'refs/heads/main'` guard only stops the checked-in workflow; anyone who can push a modified workflow to another branch can delete the `if:` line and still read repo-level secrets.
- **Compromised code on `main`:** once a job runs legitimately on `main` inside the `prod` environment, environment scoping cannot prevent malicious code in that job from exfiltrating `prod` secrets or abusing an OIDC token at runtime.
- **Admin bypass:** if rulesets or environment protection rules allow admins to bypass without review, a compromised owner account can modify both the workflow and the ruleset.
