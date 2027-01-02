---
name: implement-rfc
description: Implement or resume one RFC through its issues and close it. Also imports RFC packs, inspects board status or usage, prepares human acceptance and verifies closeout.
---

# Implement an RFC

Load the `spec-toolkit-core` skill. `TOOLS` is its folder. If it isn't installed, say so, give
`mask bundle install agentskills/spec-toolkit` and change nothing. `ROOT` is the absolute consumer checkout.

Deliver one RFC and stop. Its issues build it, and each is worked the way the `implement-issue` skill works one.

- For drafts use `author-rfc` and, when needed, the offline pack kit in
  `TOOLS/examples/milestone-plans/`. `grill-rfc` is optional.
- For a whole spec, a spec package or several RFCs, use `implement-spec`. It comes back here for each RFC.
- For usage alone, follow `TOOLS/references/routing-audit.md` for one-day role
  counts or `TOOLS/references/usage-collection.md` for metadata archives.
  Neither requires a board or execution preflight. Stop after reporting the
  requested usage.

## Select the workflow

For personal storage or a remembered external tracker, first read
`TOOLS/references/personal-storage.md`. Run
`TOOLS/scripts/project_config.py --repo-root ROOT --compact` in the selected mode.
Read the reported `project.md` and applicable repository instructions.
Inspect individual `project.json` link roots only for link work.

## Limited requests

Stop at the requested operation. Skip implementation dispatch.

- **Status** — Use `TOOLS/references/bookkeeping.md` to inspect the
  scoped live queue and closeout. Leave source, board and agents unchanged.
- **File or check tracker capabilities** — Use **Individual filing** there.
  The coordination pilot in `TOOLS/references/local-coordination.md` requires an
  explicitly isolated fixture. Never switch writers to retry a failed operation.
- **Adapter preview** — Check only the connections selected in
  `TOOLS/references/toolkit.md`. Installation grants no authority.
- **Review only** — Use `TOOLS/references/verification-and-closeout.md`
  for the exact candidate. Respect independence requirements and leave
  unavailable review pending. Review grants no repair authority.

## Import, execute, resume or close out

Follow `TOOLS/references/strategy-selection.md`. Save the
`TOOLS/scripts/execution_strategy.py resolve --json` result with the continuation.
Read `TOOLS/references/engineering-contract.md`, then **only the selected recipe
entrypoint**. It owns role checks and execution.

- For new or interrupted intake, follow [Import](references/import.md).
  An import-only request ends after verifying the import, before any claim.
  For one RFC of a spec package, follow **Bring it in** in `TOOLS/references/packages.md`.
- If the accepted RFC includes or links to a spec change, put it in place first
  as in `TOOLS/references/specs.md`. `implement-spec` has already done that for its RFCs. Use the
  comparison there for every card that names a spec.
- If the RFC has no issues yet, write them with `author-issue` and file them as the project does.
- Work the issues in order, each as in **One issue** in `TOOLS/references/work.md`. When one is finished, go on to
  the next without asking. A blocked issue holds only what depends on it. The RFC's own
  criteria decide when it's done, not the last card.
- For an adopted plan bind the milestone. A designated integrator under
  `coordinator-integrator` follows `TOOLS/references/milestone-integration.md`.
- For required human review follow `TOOLS/references/attendance.md`
  in the session's mode. Any safety restriction stops autonomous dispatch
  for human review. Never retry, rephrase or reassign denied work.
  For ordinary quota refusals only, where the recipe permits, consult
  `TOOLS/references/quota-fallback.md` before changing models.

Preserve the mandate, amendments, outcomes, evidence and remaining obligations
across commits and context resets. Continue to acceptance or the user's stop
boundary. Reconcile writers and record a new segment before changing strategy.
Source rendering alone cannot demonstrate host loading.

The RFC is delivered when its criteria hold where people use the result, the project's closing steps pass and **Close an RFC** in
`TOOLS/references/specs.md` is settled. For a requested part,
stop when that part is delivered and leave the RFC open.
