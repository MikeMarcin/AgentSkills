---
schema: "implement-rfc.card.v1"
id: "ASK-0179"
title: "Close RFC-ASK-0030 against the reviewed evidence"
status: "Done"
rfcs: ["RFC-ASK-0030"]
depends_on: ["ASK-0176","ASK-0177","ASK-0178"]
closeout_for: ["RFC-ASK-0030"]
metadata: {"criterion_coverage":["RFC-ASK-0030-AC01","RFC-ASK-0030-AC02","RFC-ASK-0030-AC03","RFC-ASK-0030-AC04"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0030-AC01","outcome":"pass","revision":"f08c0b7bfdd136d39cc88326f6e43be085912fc1","evidence":{"kind":"observation","detail":"Three public AgentDocs fixture tests passed offline without Curator. Verified current working and tree inputs, standalone installs, per-task scoping, conflict and local reference diagnostics, branch spec diff and ADR. Consumer-specific adapter code was not migrated."}},{"criterion":"RFC-ASK-0030-AC02","outcome":"pass","revision":"f08c0b7bfdd136d39cc88326f6e43be085912fc1","evidence":{"kind":"observation","detail":"Three public AgentDocs fixture tests passed offline without Curator. Verified current working and tree inputs, standalone installs, per-task scoping, conflict and local reference diagnostics, branch spec diff and ADR. Consumer-specific adapter code was not migrated."}},{"criterion":"RFC-ASK-0030-AC03","outcome":"pass","revision":"f08c0b7bfdd136d39cc88326f6e43be085912fc1","evidence":{"kind":"observation","detail":"Three public AgentDocs fixture tests passed offline without Curator. Verified current working and tree inputs, standalone installs, per-task scoping, conflict and local reference diagnostics, branch spec diff and ADR. Consumer-specific adapter code was not migrated."}},{"criterion":"RFC-ASK-0030-AC04","outcome":"pass","revision":"f08c0b7bfdd136d39cc88326f6e43be085912fc1","evidence":{"kind":"observation","detail":"Three public AgentDocs fixture tests passed offline without Curator. Verified current working and tree inputs, standalone installs, per-task scoping, conflict and local reference diagnostics, branch spec diff and ADR. Consumer-specific adapter code was not migrated."}}]
---

# Close RFC-ASK-0030 against the reviewed evidence

[Install AgentDocs in an unfamiliar repository](../../rfcs/RFC-ASK-0030-agentdocs.md#acceptance) · [guidance](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#guidance) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Demonstrate clean installs and repeatable guidance selection with the optional module absent. Record the adapter parity checks and any unresolved conflicts.

RFC_BASE_SHA: 533cae4ff958eea6b6a6938b467a239c661e303c

The authorized execution owner records the real pre-implementation baseline before changes. The dependencies above are the planned implementation cards. Check each requirement against its exact revision and retain unresolved human, native or external obligations. A draft check cannot satisfy these rows.

| Criterion | Primary card | Required observation | Outcome | Evidence and implementation revision |
|---|---|---|---|---|
| RFC-ASK-0030-AC01 | ASK-0176 | Install on a small non-AITO repository and a multi-project fixture. Preview twice, apply once, rerun and verify no overwritten instructions, unrelated files, required service or archive dependencies. | Passed | test_guidance.test_clean_install, two offline environments, two previews, guarded apply and no-op replay (4c396f206c894634a67167b0998ceb400e480eb7) |
| RFC-ASK-0030-AC02 | ASK-0177 | For one path and two tasks, show the exact applicable sources in a fresh worktree and after an uncommitted edit. A conflicting rule exposes both authorities and an old cache cannot override the files. | Passed | test_current, two tasks and worktrees, conflicting working edit and revision read (fee6b6cbae61cc39be3f6ca5d6de703ab6a3b955) |
| RFC-ASK-0030-AC03 | ASK-0177 | Introduce a broken local target and a changed source anchor. Focused validation identifies each location and executes no document command. A legitimate branch update clears the finding after review. | Passed | test_current, invalid links and source anchor diagnosed without executing text (fee6b6cbae61cc39be3f6ca5d6de703ab6a3b955) |
| RFC-ASK-0030-AC04 | ASK-0178 | Review a contract change as one ordinary Markdown diff with its code. A checkout of the previous revision still describes the previous behavior, and a linked ADR explains the choice. | Passed | test_contract_diff, two working contracts and separate ADR in ordinary branch diff (5d91e6f66513f789f3b79fed44be0da22ff1df65) |

Keep the RFC open if any required observation is missing. Record integration identity and any remaining follow-ups in the live closeout only.

## Execution record

Closeout review runtime: direct primary self-review. No independent reviewer or host loading claim.

Local main integrated the complete pack at `0ced9ea6248ad84a0d5cbd8ad30c6365a1689a9b`. See the [integrated checks](../../rfcs/plans/spec-driven-development-toolkit/CONTINUATION.md).
