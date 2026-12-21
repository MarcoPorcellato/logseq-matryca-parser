---
type: SecurityThreatModel
title: Daily repository metrics threat model
description: Trust boundaries, controls, failure policy, and residual risks for the self-mutating GitHub traffic archive.
status: stable
classification: active
audience: maintainers
owner: logseq-matryca-parser
authority: source_repository
execution_mode: reviewed
last_verified: 2026-12-20
verified: 2026-12-20
stale_after: 2027-03-20
okf_profile: matryca_okf_inspired_quality
okf_spec_version: null
supersedes: null
superseded_by: null
---

# Daily repository metrics threat model

The 2026-11-14 review compares this source contract with the workflow and
archive script. Live token scope, effective permissions and hosted-run
qualification remain unknown until the residual receipts below are obtained.

The 2026-12-20 review found the job restricted to `refs/heads/main` at
03:00 UTC or on manual dispatch. The workflow does not separately check the
dispatcher's role. Both actions are pinned by commit. Checkout selects
`main` and fast-forwards before collection, so the executed source need not
equal the triggering SHA. Checkout retains the job token for Git; only the
collection step maps `METRICS_TOKEN` to the script's `GITHUB_TOKEN`.
The workflow stages `metrics/`, but the credential is not path-restricted.

## Decision

The metrics archive may continue only as a default-branch, scheduled or
maintainer-dispatched workflow. It is a deliberately self-mutating path and is
not part of pull-request CI. Metrics are derived, aggregate repository data;
they never authorize product, release, or community decisions by themselves.

## Assets and trust boundaries

| Asset or boundary | Threat | Required control |
|---|---|---|
| `METRICS_TOKEN` | Disclosure or use outside the target repository | Fine-grained token restricted to this repository with **Administration: read** only; pass by environment; never print or accept it as a CLI argument |
| Workflow `GITHUB_TOKEN` | Unintended repository writes | Workflow default is `contents: read`; only the metrics job receives `contents: write`; checkout and push are hard-coded to `main` |
| Checked-out code | Untrusted PR code executing with write authority | No `pull_request` or `pull_request_target` trigger; job requires `refs/heads/main`; checkout explicitly selects `main` |
| GitHub API responses | Oversized, malformed, or attacker-influenced data | Fixed API host; the trusted workflow supplies `github.repository`, while standalone CLI use may select a repository; versioned API header, 30-second timeout, 2 MB response cap, strict top-level shape checks, field allowlist |
| `metrics/` archive | Partial or corrupt writes | Validate all five responses before mutation; replace each JSON file atomically, not the archive as a unit |
| Concurrent default-branch updates | Lost commits or forceful overwrite | One concurrency group, fast-forward before collection, bounded rebase/push retries, no force push |
| Archived paths and referrers | Personal or sensitive analytics | Allowlist aggregate fields and labels; treat free text as untrusted, not anonymized. There are no dedicated username or IP fields. |

GitHub documents that repository traffic endpoints require a fine-grained token
with repository **Administration: read** permission. That token is distinct
from the job-scoped `GITHUB_TOKEN`, which performs the bounded `metrics/` push.

## Failure and retry policy

- Each API request has a bounded size and timeout.
- HTTP 408, 429, 500, 502, 503, and 504 responses plus transient transport failures receive at
  most three attempts with short linear backoff.
- Decoding and JSON syntax errors share the three-attempt limit. Authentication,
  authorization, schema and size failures stop collection without that retry.
  Missing counts or asset lists can default to zero or an empty list. The
  releases request is not paginated; a snapshot is not a full release history.
- No archive file is changed until all five endpoint payloads pass structural
  validation. Invalid existing JSON may be treated as empty, and migration can
  remove the legacy file. A later write failure does not roll back prior files.
- Push conflicts receive at most five rebase-and-push attempts. Failure leaves
  the workflow red; it never force-pushes or silently discards another commit.

## Prompt-injection and code-execution boundary

Referrer names, content titles, paths, release text, and asset names are data.
The script copies only named scalar fields into JSON and never evaluates them,
constructs shell commands from them, follows their links, or treats them as
agent instructions. No fetched value controls the checkout, branch, command,
filesystem root, or token scope.

## Residual gates

The source tree proves the intended design, not the live secret or repository
configuration. Before calling this path qualified, a maintainer must record:

1. the exact workflow commit and successful terminal run;
2. the `METRICS_TOKEN` repository restriction and Administration-read-only
   permission, without recording its value;
3. the workflow's effective `GITHUB_TOKEN` permission receipt;
4. the resulting commit's scope, which must contain only `metrics/` changes;
5. a rotation or deletion date for the long-lived metrics token.

## Verification

```bash
pytest -q tests/test_archive_repository_metrics.py tests/test_quality_gate_contract.py
make all
git diff --check
```

Related implementation:

- [daily metrics workflow](../../.github/workflows/daily-metrics.yml)
- [archive script](../../scripts/archive_repository_metrics.py)
- [agent action contract](../reference/AGENT_ACTION_CONTRACT.md)
