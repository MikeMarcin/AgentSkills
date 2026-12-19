---
id: "RFC-ASK-0028"
title: "Coordinate workers without moving Markdown files"
status: Implementing
metadata: {"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
---

# Coordinate workers without moving Markdown files

## Problem and grounded current behavior

Two worktrees can each be locally correct and still allocate the same next number or both move the same Ready card. The [saved board tools](assets/spec-driven-development-toolkit/SOURCE_MAP.md#authoring-and-boards) guard a checkout, write counter and reservation files and move cards between status folders. They do not establish a single cross-machine claim. Replacing Markdown with database rows would lose branch-local drafts, easy `rg` search and ordinary merges.

## Proposed behavior and boundaries

These requirements govern only a realm explicitly selecting the shared backend. Preserve [project and external modes](RFC-ASK-0034-external-trackers.md) independently, including Git-based status and reservation rules there. In personal storage Git paths and references below belong to the private tracker, never the product repository.

### One writer per fact

| Fact | Authority | What travels across the boundary |
|---|---|---|
| Card text, proposed dependencies, specs, ADRs, code and guidance | Git | Stable relative path, repository key, readable ref, exact commit and blob identity |
| IDs, accepted card revision and dependency projection, active claim, ownership, workflow state and linked receipt references | One SQLite-backed coordination API per selected realm | Versioned transaction result and current state with a monotonically increasing generation |
| Review decision and evidence bytes | Review origin or its explicitly designated host | Immutable handback identity and digest |
| Integrated code | Git at the nominated integration ref | Independently verified landing receipt binding the actual integrated revision to the change and checks |

A realm is the configured coordination scope. Key work by realm, project and kind plus existing ID. An umbrella such as AITO can include application and library projects. Preserve historical IDs and explicit cross-project links. RFCs and cards have separate key spaces even when suffixes match. A project alias must resolve uniquely before a write. Reject exhaustion, duplicates and unknown bindings. The selected service uses local persistent storage and short serialized write transactions. Clients never share a database file over a network. No code checkout, broad NAS access, repository credentials or browser board is needed by the service.

Use a stable path such as `issues/APP-0042.md`. Branches may edit independently and merge normally. In shared mode, remove live owner, status and rapid receipt changes from the authoritative file model. Project the original v1 Backlog front matter and lane tree when exporting to legacy tools, with an explicit snapshot version. An intake copy stays immutable. A legacy status in a branch cannot override a live transition. Do not silently point the old lane validator at a new storage mode. The current pack still uses the unmodified v1 format.

### One allocation path

1. The caller records a durable operation key **before** sending. Validate immutable source identity, destination project mapping, unique typed placeholders and dependency closure. Resolve explicitly declared existing work to verified identities. Never clone a matched live issue. For a pack use a stable source namespace and the digest of its logical file set, independent of ZIP timestamps. For a single issue use a saved filing UUID and draft digest. Include the mapping policy and destination in the request fingerprint.
2. Under one transaction check permission, previous key and fingerprint, then the unique logical source binding. An identical retry, including a second caller presenting the same pack identity to the same target, returns the original map. Different content for the same key or bound source conflicts and returns the prior reference for reconciliation. A deliberate new edition requires an explicit reconciliation or new source identity. Concurrent unrelated filings use the same high-water table. Allocate all fresh typed IDs, record every mapping, new high-water values and the durable receipt together or commit none. Never recycle a burned number. Reject an import spanning unrelated authorities before allocation.
3. The result is initially **reserved**, discoverable as awaiting publication and unclaimable. The caller rewrites filenames, links and typed references on the authorized branch, preserving milestone IDs, exits and original packet provenance. Allocation and status transitions write nothing to main. Provide a readable Git ref, pinned commit, stable path and blob for each body. A second authorized reader or trusted repository adapter verifies access and content using its own local permissions. Register a complete validated set atomically before dependent work is eligible. A missing ref, incomplete remap or digest mismatch remains pending. Repair publication against the original map or retire the reservation with a reason. Retries do not allocate again.
4. Resolve a premerge card by ID to that locator. Fetch the named object through normal Git access and verify it. Ref movement alone never changes the pinned object. Retain the source ref until a verified integration locator replaces it. A caller without access sees an unavailable item within its authorized scope and cannot claim from cached text. After an ordinary merge, register the landed locator and preserve prior identities. Changed content or dependency bindings require an expected-version update and invalidate affected work until reconciled. No distributed transaction between Git and SQLite is assumed.

### Claims and recovery

Use authenticated account **and** distinct worker session identity, including two invocations by one person. A claim compares project, item, expected row version, verified base commit, card blob and effective prerequisite bindings in one transaction. Only one eligible Ready row becomes In Progress. Return a claim ID and increasing generation scoped to that session. Failed comparisons yield a conflict and permitted current facts. A paused or human-pending item retains its candidate and an explicit disposition. A release by the owner relinquishes authority. Reassignment requires the authorized coordinator, a reason and reconciliation of outstanding effects. It advances the generation even for the same account. Elapsed time can raise a stale warning, never transfer authority by itself.

Require current authority epoch, session, claim generation, item version, applicable base and card identity on protected writes including finish, release, rebind, evidence attachment and submission for landing. Compare them and the still-required evidence again inside the transaction. Reject stale generations after release, takeover, restore, material revision or a superseding decision. Quiesce affected writers and examine work already produced before reassigning. A stale result can be retained as historical evidence outside the protected transition. A coordination API cannot prevent local edits or unauthorized external Git operations. The authorized integrator checks the same binding immediately before integration and records the actual resulting commit afterward.

All mutations use an operation key and request fingerprint. Within authorized scope keep the immutable operation receipt distinct from a freshly read current state. An exact replay returns the original outcome, **plus** current owner, generation and status as of that read, never a renewed lease. A changed payload under an existing key conflicts. If the current state cannot be refreshed, report ownership unknown. After a lost reply look up the operation, replay the original request if unresolved and compare current authority before doing anything else. Never infer authority from an old success response.

### Dependency evidence and offline behavior

Record the prerequisite fact per edge with its target identity, applicable revision and evidence source. Existing `depends_on` edges keep their consumer's Done semantics. Explicit new edges can require accepted review of a particular candidate, a verified landing at the target, or completed acceptance. An accepted review can release a design-dependent task while an integration-dependent one remains blocked. A rejected, pending, superseded or mismatched decision cannot release either. Landing alone supplies no missing human verdict. Ingest verified receipts once. On amendment, revocation or drift, re-evaluate affected dependents, stop affected finish and require reconciliation. Missing cross-project evidence or a cycle blocks eligibility. Never infer readiness from priority, a push or an RFC heading.

Offline workers may search Git, read time-stamped snapshots, draft new text and continue isolated local work. Queue no auto-applied claims. New shared allocations, takeovers, claim-dependent transitions and finalization fail closed. Reconnect by refreshing the binding and inspecting lost responses. A single-user local mode runs the same contract against an explicitly separate local store. An outage never activates a second authority. See the [cutover rehearsal](assets/spec-driven-development-toolkit/ROLLOUT.md) for migration and rollback.

## Decision

Choose a small service over shared folders or distributed synchronization for the first test. A local endpoint beside two worktrees suffices to test the contract. Remote placement is [open](assets/spec-driven-development-toolkit/DECISIONS.md#open-frontier-and-explicit-deferrals). Real projects need a reconciled high-water floor before opt-in.

## Acceptance

- **RFC-ASK-0028-AC01** — Race a pack retry with an ad hoc filing. One typed mapping survives lost responses, a restart and a second request key for the same pack. Changed bytes conflict and a rejected batch leaves no partial allocation.
- **RFC-ASK-0028-AC02** — Use another worktree to find the exact unmerged Markdown by ID, then merge a branch edit at its stable path. An unavailable ref remains unclaimable. No status move or allocation changes main.
- **RFC-ASK-0028-AC03** — Race two sessions on the same account. One wins. Replay the lost winning response after reassignment. It shows the original success and different current ownership. The old worker cannot alter the item.
- **RFC-ASK-0028-AC04** — Disconnect, edit locally, reconnect after a card revision change and try to finish with the stale binding. Observe no shared transition, fallback allocator or discarded local work.
- **RFC-ASK-0028-AC05** — Compare accepted review, landing and existing Done edges for one prerequisite. Missing evidence, a superseded candidate, a cycle and an unverified cross-project receipt each hold affected dependents.
- **RFC-ASK-0028-AC06** — Rehearse opt-in and rollback from an older board including reservations, unfinished reviews and claims. One writer survives, IDs stay unique and all workflow state is accounted for.

## Work and implementation handoff

- [ASK-0168](../issues/30-in-progress/ASK-0168-allocate.md) · Resolve both intake paths to one stable Git locator
- [ASK-0169](../issues/10-backlog/ASK-0169-claim.md) · Prevent two sessions from finishing one claim
- [ASK-0170](../issues/10-backlog/ASK-0170-edges.md) · Release only dependents whose evidence is satisfied
- [ASK-0171](../issues/10-backlog/ASK-0171-switch.md) · Rehearse switching a legacy project without two writers
- [ASK-0172](../issues/10-backlog/ASK-0172-close-shared-state.md) · Closeout

Use the [canonical milestone plan](plans/spec-driven-development-toolkit/milestone-plan.json) and [implementation entrypoint](assets/spec-driven-development-toolkit/IMPLEMENTATION_PROMPT.md). See [decisions and readiness](assets/spec-driven-development-toolkit/DECISIONS.md) before selecting work.
