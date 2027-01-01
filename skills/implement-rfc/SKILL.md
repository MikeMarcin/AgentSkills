---
name: implement-rfc
description: Import RFC packs, implement or resume RFC milestones, inspect board status or usage, prepare human acceptance and verify closeout.
---

# Implement an RFC

Resolve helpers from this skill. `ROOT` is the absolute consumer checkout.

- For drafts use `author-rfc` and, when needed, the [offline pack kit](examples/milestone-plans/README.md).
  `grill-rfc` is optional.
- For usage alone, follow [Routing audit](references/routing-audit.md) for
  one-day role counts or [Usage collection](references/usage-collection.md)
  for metadata archives. Neither requires a board or execution preflight.
  Stop after reporting the requested usage.

## Select the workflow

For personal storage or a remembered external tracker, first read
[Personal storage](references/personal-storage.md). Run
`scripts/project_config.py --repo-root ROOT --compact` in the selected mode.
Read the reported `project.md` and applicable repository instructions.
Inspect individual `project.json` link roots only for link work.

## Limited requests

Stop at the requested operation. Skip implementation dispatch.

- **Status** — Use [Bookkeeping](references/bookkeeping.md) to inspect the
  scoped live queue and closeout. Leave source, board and agents unchanged.
- **File or check tracker capabilities** — Use
  [Individual filing](references/bookkeeping.md#individual-filing).
  The [coordination pilot](references/local-coordination.md) requires an
  explicitly isolated fixture. Never switch writers to retry a failed operation.
- **Adapter preview** — Check only selected [toolkit](references/toolkit.md)
  connections. Installation grants no authority.
- **Review only** — Use [verification and closeout](references/verification-and-closeout.md)
  for the exact candidate. Respect independence requirements and leave
  unavailable review pending. Review grants no repair authority.

## Specification targets

`implement-spec` and `implement-issue` have their own steps. If an older
version of either sent you here, follow [Start, bound and hand over work](references/work.md)
for its target, with [Working with a spec](references/specs.md) for a spec
change and **One issue** for a single issue. Keep that command's stopping point.
RFC invocations retain RFC scope and semantics.

## Import, execute, resume or close out

Follow [Strategy selection](references/strategy-selection.md). Save the
`scripts/execution_strategy.py resolve --json` result with the continuation.
Read the [Engineering contract](references/engineering-contract.md), then
**only the selected recipe entrypoint**. It owns role checks and execution.

- For new or interrupted intake, follow [Import](references/import.md).
  An import-only request ends after verifying the import, before any claim.
- If the accepted RFC includes or links to a spec change, put it in place first
  as in [Working with a spec](references/specs.md). Use its comparison for every
  card that names a spec.
- For an adopted plan bind the milestone. A designated integrator under
  `coordinator-integrator` follows [Milestone integration](references/milestone-integration.md).
- For required human review follow [Attendance](references/attendance.md)
  in the session's mode. Any safety restriction stops autonomous dispatch
  for human review. Never retry, rephrase or reassign denied work.
  For ordinary quota refusals only, where the recipe permits, consult
  [Quota fallback](references/quota-fallback.md) before changing models.

Preserve the mandate, amendments, outcomes, evidence and remaining obligations
across commits and context resets. Continue to acceptance or the user's stop
boundary. Reconcile writers and record a new segment before changing strategy.
Source rendering alone cannot demonstrate host loading.

The RFC is delivered when the project's closing steps pass and **Close an RFC** in
[Working with a spec](references/specs.md) is settled. For a requested part,
stop when that part is delivered and leave the RFC open.
