# Egress Block Negative Test (`egress-demo.yml`)

> Date-stamped `2026-12-13`. Hosted negative test with zero secrets, no repository checkout, and no outbound payload data.

## What It Proves

`.github/workflows/egress-demo.yml` demonstrates runtime outbound egress enforcement on a GitHub-hosted Ubuntu runner using `step-security/harden-runner` (pinned to commit SHA `a0aec960f8e7f7f2a0335a089fb53d28a4bedeab`, tag `v2.24.0`) in `egress-policy: block` mode with `disable-telemetry: true` and `allowed-endpoints` restricted to `github.com:443`.

The job then issues a read-only `HEAD` request (`curl --max-time 10 --head`) to a reachable public HTTPS host (`pypi.org`) that is **not** in `allowed-endpoints`:
- The step **passes** only if `curl` fails (egress blocked).
- The step **exits 1** if the request succeeds.
- No secrets, tokens, or repository data are present in the job or sent in the request.

## How to Run

Trigger the workflow manually on `main` (it uses `on: workflow_dispatch` only):

```bash
gh workflow run egress-demo.yml
```

Inspect the run and verify the blocked egress message in the job logs:

```bash
gh run list --workflow=egress-demo.yml --limit 5
gh run view <run-id> --log
```

## Limits

- **GitHub-hosted Ubuntu runner scope:** This workflow demonstrates egress blocking on GitHub-hosted Linux runners. For self-hosted Kubernetes runners, enforce network-layer egress policy at the cluster/CNI level (e.g., Cilium egress policies in `secure-k8s-lab`).
- **Does not stop exfiltration via allowed endpoints:** Any host listed in `allowed-endpoints` (such as `github.com:443` or an allowed package registry/cloud API) remains reachable; an attacker who compromises a job can still exfiltrate data through an allowed endpoint (for example, by posting to a public GitHub Gist or issue if permitted).
- **Does not replace least-privilege or secret scoping:** Egress filtering is defense-in-depth; once code executes inside a privileged job, it still shares the job's runtime credentials and OIDC tokens against any allowed endpoint.
- **Step ordering matters:** `step-security/harden-runner` must be the **first** step in the job; any action or script running before it executes without egress filtering.

## Evidence

Run [49145353710](https://github.com/teodorio95-portofolio/cicd-trust-boundaries/actions/runs/49145353710) (2026-12-13): the positive control reached `github.com:443`; the request to `pypi.org` failed with `curl: (7) Failed to connect to pypi.org port 443 after 1 ms`, and the step printed `PASS: egress to pypi.org was blocked as expected`.
