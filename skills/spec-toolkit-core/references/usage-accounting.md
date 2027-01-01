# Usage accounting, quota snapshots and multi-arm studies

Read when running `usage_quota.py`, `usage_report.py`, outcome accounting or
multi-arm strategy comparisons. For ordinary local capture, see
[Local usage capture](usage-collection.md).

## Explicit quota snapshots (`usage_quota.py`)

```sh
python3 .agents/skills/spec-toolkit-core/scripts/usage_quota.py codex \
  --account-label codex-main --machine mac-main --out-dir /local/quota
```

Initializes the installed Codex app server to read account rate limits (may
contact the provider; starts no thread/turn and never changes auth/billing;
failed reads stay unknown). Import saved snapshots via `usage.py --quota-dir`.
`claude-stdin` parses piped Claude status-line JSON offline without installing
hooks; `manual` takes explicit provider + observed percentage/balance. Keep
opaque pools, account windows, credits and project consumption separate — never
infer model-to-pool mappings or project debits.

## Offline accounting and outcomes (`usage_report.py`)

```sh
python3 <asset-root>/scripts/usage_report.py CAPTURE.zip --out NEW_DIRECTORY
```

Produces immutable archive validation, reconciled ledger, grouped CSV and
Markdown report (`--help` for `--outcomes`, rate cards and `--experiment`).

- **Reconciliation**: Codex `token_usage_record` requires owning thread +
  response ID (duplicates count once; conflicts/missing IDs stay unknown).
  Native response totals take precedence over legacy cumulative counters (never
  summed; uncorroborated discrepancies remain in the ledger). Unknown shapes
  stay visible and never mean zero usage.
- **Lineage**: `session_lineage` and `families` follow explicit parent links
  transitively without fetching unselected histories; missing/cyclic parents
  stay unknown and roles never assign tasks or outcomes.
- **Outcomes (`implement-rfc.outcomes.v1`)**: Absent `--outcomes` yields
  `outcome_input: missing` and null per-accepted-task ratio; an empty supplied
  file yields observed zero. Acceptance comes only from explicit outcome
  records (derived from closeouts, not completion text or timestamps). Reopened
  tasks leave the accepted denominator while review/repair/recovery still count
  toward all-in consumption. Price estimates from dated rates are not
  subscription charges; heterogeneous backlog runs cannot auto-promote profiles.

## Multi-arm strategy studies (`implement-rfc.experiment.v2`)

Join strategy/arm/attempt identity through exact outcome assignment session
intervals (optional fields: `study_id`, `arm_id`, `strategy`, `topology_id`,
`recipe_revision`, `phase`, `cost_bucket`, `coverage`, `route_ownership`,
`deviations`). V2 reconciles once across all captures so duplicate native
owning responses are not double-counted; V1 retains single-dimension semantics.
Declare `semantics: inclusive` + `coverage: whole_attempt` only when evidence
establishes both (replaces covered visible components without inferring role
breakdowns). Keep study drafts unlaunchable until inputs, routes, budgets and
isolation are bound, and keep shared judging/setup in distinct cost buckets.
