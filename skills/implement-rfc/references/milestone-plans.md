# Plan-first execution

The user sets scope and authority. Live requirements define acceptance.
A card records work and acceptance. A milestone groups work into an integrated
outcome with its own exits. The selected recipe decides who owns execution,
dispatch and context changes.

## Resolve and bind

Run the installed `scripts/milestone_plan.py discover --repo-root ROOT --target ID`
for a live RFC or issue. For raw intake use `--source-root PACK`. An explicit
`--plan` is relative to that source. Check the user's selection, adopted links,
manifest or entrypoint pointers, root convention and legacy documents.

- **Absent** — Define the outcome, obligations and checks on the selected
  work and execute in the same context. A standalone card without an adopted
  plan uses the board. Skip the milestone checkpoint commands that require
  a plan. No synthetic RFC, planner or approval is needed.
- **Invalid, ambiguous, unsupported or stale** — Resolve the actual conflict.
  Never interpret a failed discovery as absence. For interrupted adoption retry
  the original source and map, preserving published provenance.
- **Legacy or partial** — Follow [adaptive preparation](#adaptive-preparation).
  Preserve grouping, intent and outstanding scope. Continue in the same context.
- **Authored plan** — Preserve its outcomes, ordering and exits. For raw intake
  the authorized owner reserves and remaps IDs, imports, captures the baseline
  and adopts with `adopt --id-map FILE` using the real relative source map.
  Preserve the packet and LIVE_IMPORT. Keep one canonical JSON under
  `<rfc_root>/plans/<plan-id>/`. Generate `MILESTONES.md` from that plan.
  Resume via card `milestone_plan: {id,path}` or RFC metadata/Markdown links.

For an adopted milestone use the recipe's binding helper. Direct, native and
planner primaries use `scripts/milestone_checkpoint.py bind/check`. Preserve
selection, run, segment, mandate revision, repository state and binding with
the current continuation. Supply accepted milestones only from actual evidence.
The helper computes fingerprints. Use `--json` for machine output.

Check bound branch, target, definition, prerequisites, obligations and exits
against live sources. Resolve external dependencies and human waits before
claiming eligible work. Workers may receive authorized multi-card projections.
They cannot select more work or own board changes or commits.

### Adaptive preparation

For legacy `needs-normalization`, write a bounded JSON proposal grounded in
the original stages. Run `prepare --source-root SOURCE --proposal proposal.json
--target ID --repo-root ROOT --json` before adoption. This only checks the
proposal. Preserve the immutable source and complete receipt, including
`source_evidence` text, relative path and SHA-256. Use
`adopt --source-root SOURCE --plan proposal.json` and keep its normalized
JSON receipt alongside the first. Resume from the adopted JSON.

For partial coverage keep `unplanned_work` until decomposed. Before publishing
a refinement use `check-amendment --plan CURRENT --proposal PROPOSED --reason TEXT
--source-basis TEXT`. It requires unchanged identity, scope, work selectors and
exits and reports affected milestones. Keep whole-source work intact. A Rejected
RFC and its cards cannot be scheduled. Changed requirements or exits need
explicit reconciliation. A check cannot authorize publication.

For narrower work use `bind` or `inspect` with a consumer-relative
`--projection FILE` listing nonempty typed work within the milestone.
Original exits and source identity stay bound. Completion covers only the
projection. Use `inspect` to find transitive, missing, unfinished, excluded
or external prerequisites and unplanned work. Check eligibility on the board.

Before amendment, reconcile affected writers and effects, renew affected
bindings and retain exact pending candidates. Keep acceptance state outside
the plan. Future-only refinements preserve unchanged current definitions
with unchanged prerequisite and requirement fingerprints.

## Complete and continue

Record the binding, acceptance for every obligation and exit, evidence
references and continuation intent, reason, detail and next milestone.
Use the recipe's checker with existing accepted observations. It checks
consistency and current projections. The engineering owner judges evidence.

Card completion, commits and headings are progress. Continue constituent work
and corrections under the selected recipe. Missing exits, changed requirements,
shortened scope, stale or duplicate returns and unknown writers cannot justify
advancing. Reconcile all task commands, descendants and writer effects before
replacing an owner or recovering. Preserve unfinished work and permissions.
After safe release, `independent-work` may advance an independently eligible
milestone while another is blocked or human-pending. Preserve its handoff.

Required human and native evidence remains open until supplied. Keep historical
records intact. Never hot-upgrade active work or infer host loading from rendering.
