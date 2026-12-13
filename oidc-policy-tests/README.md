# OIDC trust policies

**Policy validation, no live cloud federation.** All claims are synthetic. The
fixtures use the placeholder account `000000000000` and project
`teodorio95-portofolio/example-repo`. Verification needs no tokens or cloud
credentials.

| Fixture | Conditions |
| --- | --- |
| `github-trust.json` | AWS IAM trust for `token.actions.githubusercontent.com`. Requires `aud=sts.amazonaws.com` and the exact `repo:teodorio95-portofolio/example-repo:environment:release` subject. |
| `gitlab-trust.json` | AWS IAM trust for `gitlab.com`. Requires `aud=sts.amazonaws.com` and the exact default GitLab subject for the example project on branch `main`. |
| `gitlab-release-claims.json` | Local model of the GitLab release gate. Requires the audience, exact `project_path`, `ref_protected=true`, `environment=release`, and `environment_protected=true`. The protection flags use GitLab token string values. |

For GitHub, an environment-bound subject omits the branch. Configure the
`release` environment's deployment branch rules to enforce where the job can
run. The tests reject a branch-form subject and leave live GitHub environment
configuration outside the local model.

For GitLab, the IAM policy binds the project and branch through `sub`. The
separate release-gate fixture represents protected refs, protected environments,
and release job rules that must also be configured in GitLab. AWS sees the
same allowed subject for any job on that project and branch with the configured
audience. The local gate does not add custom IAM condition keys or enforce
release-only access inside AWS.

## Run the tests

From `oidc-policy-tests/`:

```sh
UV_CACHE_DIR="$PWD/.uv-cache" uv run --no-project --with pytest==8.4.2 python -m pytest -q
```

The evaluator models a single `Allow` statement with scalar string claims.
Conditions for different keys and operators are ANDed. Multiple policy values
for one key are ORed. `StringLike` supports IAM's `*` and `?` wildcards. The
separate pinned-subject rule rejects a wildcard subject even when those
conditions match. This simplified evaluator does not implement AWS's IAM engine,
verify JWT signatures or expiry, simulate IAM policy composition, or call STS.

## Optional OpenTofu validation

This fixture requires OpenTofu 1.6 or later and AWS provider 6.0.0. Both example
roles use the JSON files above as their trust policy source. Run from
`oidc-policy-tests/`:

```sh
tofu -chdir=tofu fmt -check
CHECKPOINT_DISABLE=1 tofu -chdir=tofu init -backend=false -input=false
CHECKPOINT_DISABLE=1 tofu -chdir=tofu validate
```

Initialization installs the AWS provider. Validation covers configuration and
provider schema only. No plan, apply, backend, or cloud account is used.
