# Plan-first execution

The user sets scope and authority. Live requirements define acceptance.
A card records work and acceptance. A milestone groups work into an integrated
outcome with its own exits. The selected recipe decides who owns execution,
dispatch and context changes.

## Resolve and bind

Run the installed `scripts/milestone_plan.py discover --repo-root ROOT --target ID`
for a live RFC or issue. Check the selected plan, adopted links and any
legacy documents. An explicit `--plan` is relative to the source root.

- **Absent** — Define the outcome, obligations and checks on the selected
  work and execute in the same context. A standalone card without an adopted
  plan uses the board. Skip the milestone checkpoint commands that require
  a plan. No synthetic RFC, planner or approval is needed.
- **Invalid, ambiguous, unsupported or stale** — Resolve the actual conflict.
  Never interpret a failed discovery as absence.
- **Legacy or partial** — Follow [adaptive preparation](#adaptive-preparation).
  Preserve grouping, intent and outstanding scope. Continue in the same context.
- **Adopted plan** — Resume via card `metadata.milestone_plan: {id,path}` or RFC
  metadata or links. Preserve the canonical JSON, grouping, order and exits.
- **New or interrupted intake** — Import the pack before binding. That belongs to
  `implement-rfc`.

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

### Bind one issue

Use the actual plan membership, including any criterion selectors. Run
`milestone_plan.py inspect --repo-root ROOT --target ISSUE --milestone MILESTONE
--projection FILE --json` with the selected storage arguments. The projection
is a JSON list such as `[{"issue":"APP-0001"}]` for a whole-card selector.
Carry any approved criterion subset. Resolve unmet card and milestone
prerequisites with existing evidence. Keep the plan and its exits intact.
If the issue's membership or authorized selectors are unclear, reconcile
them before claiming work.

Save the projected binding and issue acceptance state in the existing
continuation. On resume compare the live plan, requirement, prerequisite and
definition fingerprints, owner, mandate, exact candidate and pending checks.
Use the issue's checkpoint in place of a whole-milestone completion or
advancement command. Finish the card only when all of its own requirements
are satisfied. Pending or partial issue work stays open.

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

## Findings during execution

Record the originating issue, observed behavior, evidence and disposition.
Keep a finding with the observation if no new work is warranted. For independent
work use `author-issue` with `--origin` naming the original item and evidence.
File separately on the selected writer. Leave the adopted group, current
mandate, pending candidates and completed work untouched.

For proposed regrouping keep the original plan and a separate proposal (put
each generated view beside its own source). Run the amendment check above
with `--json` and one `--pending-candidate` per exact original review reference.
Keep the result alongside the evidence named by `--source-basis`. Check the
before and after paths, fingerprints, criteria, dependencies, exits, unplanned
work and omissions against the live board. The report records caller-provided
references and cannot establish that the list is complete. A conflict returns
exit 2. Even a compatible check grants no publication or scope change.

For a change within authority, quiesce affected writers, compare the original
binding again, record approval and commit the reviewed plan, links and view
together. Preserve unaffected results. Rebind affected work to the new
revision and run the normal checkpoint comparison. Retain stale results only
against their original obligations. Leave unapproved changes in the proposal.
