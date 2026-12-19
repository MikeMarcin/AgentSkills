---
name: implement-rfc
description: Import RFC packs, implement or resume milestones, check RFC board status or usage, prepare RFC human review and verify closeout.
---

# Implement RFC

Resolve helpers from this skill and use the absolute source checkout as `ROOT`.
For drafts or revisions, use `author-rfc` and the [offline pack kit](examples/milestone-plans/README.md)
when needed. Optional `grill-rfc` adds no execution gate. For managed station
launch, status, takeover or ownership guards, use `remote-station`.

For explicit personal storage or a remembered external tracker, first read
[Personal storage](references/personal-storage.md). Run
`scripts/project_config.py --repo-root ROOT --compact` in the selected mode.
Read the reported `project.md` and applicable repository instructions.
Inspect individual `project.json` link roots only for link work.

For an individual filing or a read-only tracker capability report, use
[Bookkeeping](references/bookkeeping.md#individual-filing). The optional
[local coordination pilot](references/local-coordination.md) needs an explicit,
isolated fixture. Never use it to recover a failed Git write.

For the optional [specification toolkit](references/toolkit.md), preview each
selected connection separately. Bundle membership grants no authority.

## Specification targets

For `implement-spec` use this same workflow. A single authorized card can
run directly. For a standing-spec change bind the current path and revision,
proposed diff and exact checks to the authorized work. Use the consumer's
normal change and verification process. Preserve unresolved decisions.
Create no synthetic RFC or plan. Where grouping exists, rediscover it from
the linked live source and check the saved binding before resuming. Report
competing, damaged or changed sources and reconcile affected work first.
Keep normal RFC semantics for RFC invocations.

## Limited requests

- **Status** — Inspect the selected live queue ([Bookkeeping](references/bookkeeping.md))
  and closeout without changing source, board or agents.
- **Usage** — Follow [Routing audit](references/routing-audit.md) for one-day
  local subagent role counts (`role_usage.py`), or [Usage collection](references/usage-collection.md)
  for metadata-only ZIP archives (`usage.py`). Neither status nor usage launches
  a model or runs implementation readiness.
- **Review only** — Bind the exact candidate and independence requirements.
  Use only permitted reviewers. Leave unavailable independent review pending.
  Review grants no repair authority.

## Import, execute, resume or close out

Follow [Strategy selection](references/strategy-selection.md). Run
`scripts/execution_strategy.py resolve` for the user's intent and save its
JSON with the continuation. Read the [Engineering contract](references/engineering-contract.md),
then **only the selected recipe entrypoint**. It owns role checks and execution.
Under `coordinator-integrator`, the assigned integrator enters
[Milestone integration](references/milestone-integration.md).
Only for new or interrupted intake, follow [Import](references/import.md).
For an adopted plan, bind the milestone. For required human review
follow [Attendance](references/attendance.md) for the session's mode.
For quota refusals, consult [Quota fallback](references/quota-fallback.md)
before substituting a model.

Preserve the mandate, amendments, outcome, evidence, open obligations and stop
conditions. Continue to acceptance or the user's stopping boundary across cards,
commits and context resets. Reconcile writers and record a new segment before
changing strategy. Source rendering alone cannot demonstrate host loading.
