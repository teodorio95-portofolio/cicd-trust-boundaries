# Decisions

Short ADRs. Newest last. Dates are when the decision was taken.

## ADR-001 — GitLab mirror is out of scope (2026-12-13)

`mirror-to-gitlab.yml` and its org secret stay as they are. They are not audited,
changed or documented here beyond this line.

## ADR-002 — The lint gate is a reusable workflow, not a template copy (2026-12-13)

Each repo calls `.github/workflows/workflow-lint.yml` from this repo, pinned by
commit SHA. One place to bump tool versions; callers cannot drift.
`repo-template` is mirror-only and gets nothing.

## ADR-003 — Secrets live in a `prod` environment limited to `main` (2026-12-13)

Public secret-bearing repos keep secrets in an environment whose deployment branch
policy is `main` only, with no required reviewer (the scheduler runs unattended).
Private repos on GitHub Free have no environments: a job-level
`if: github.ref == 'refs/heads/main'` guard is the accepted, weaker substitute.

## ADR-004 — Release builds do not use a shared cache (2026-12-13)

A cache written by a lower-trust job can be read by the release job (TanStack class).
Release / publish jobs build without `cache-from`/`cache-to` and without implicit
`setup-*` caches.

## ADR-005 — Gate fails on medium+ only, with no suppressions (2026-12-13)

zizmor auditor-persona findings that only matter with several maintainers
(`anonymous-definition`, `undocumented-permissions`, `concurrency-limits`) are low
or informational. The gate runs with `--min-severity medium --no-config --no-ignores`,
so callers cannot silence findings with their own config or inline ignores.
`templates/zizmor.yml` holds `rules: {}` on purpose: it documents that the baseline
suppresses nothing. `make lint` uses the same flags as the gate.
