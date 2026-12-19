---
id: "RFC-ASK-0033"
title: "Qualify the toolkit in stages and preserve a way back"
status: Implementing
metadata: {"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
---

# Qualify the toolkit in stages and preserve a way back

## Problem and grounded current behavior

A set of individually valid documents can hide an unusable workflow. The [source boundaries](assets/spec-driven-development-toolkit/SOURCE_MAP.md) span a skill library, a consumer repository and a separately proposed Hub. A successful pilot must show that people can coordinate and recover independently, with a clear cost for operating the shared pieces.

## Proposed behavior and boundaries

### Prove a narrow path first

Exercise [the two-worker scenario](assets/spec-driven-development-toolkit/PILOT.md#two-worktrees) against actual public entry points. Use two processes with independent checkout roots and distinct sessions, one private test project, a local endpoint and one human decision. Use different machines only where the test environment permits. The same account must not collapse worker identity. Keep a trace of operations, source identities, replies, notifications, pending work and resulting Git state. Prove the completed path is searchable without chat. An unavailable real human decision remains pending. Scripted responses may qualify wiring only. The [archive demonstration](assets/spec-driven-development-toolkit/PILOT.md#archive-demonstration) is separate so coordination does not depend on archive infrastructure.

### Compose without a cycle

| Surface | Smallest input and output | Optional edge |
|---|---|---|
| Authoring | Goal, issue or Markdown proposal → files and typed plan when useful | File through a configured coordinator |
| Execution | Authorized scope, requirements and adopted grouping → evidence and continuation | Selected project, external tracker or optional shared backend |
| Coordination | Typed references, actor and preconditions → operation receipt plus fresh state | Verified review and integration receipt adapters |
| Attended Review | Candidate, criteria and evidence → decisions and durable handback | Private destination, item link or Hub transport |
| AgentDocs | Root, path and task → applicable sources and diagnostics | Project adapter and explicit standing-spec roots |
| Curator extra | Selected records → reviewable proposal, catalog or history result | Read-only adapters and a chosen archive codec |
| Discovery and optimization | Brief and observations → findings and evidence files | Issue and review links |

Keep optional adapters at the edges. Respect the [existing tracker selection](RFC-ASK-0034-external-trackers.md) with no automatic migration or dual writes. A preset selects installed capabilities, version ranges, project identities, permitted inputs and endpoints. Connections exchange versioned records with stable IDs, revision or content identity, origin and applicability. An unsupported required version causes an explicit incompatibility for that action. Never coerce it to success. Reuse formats already supported by the producer. Each tool owns its own data and configuration. A preset can reference those settings and preview changes. It must not rewrite unrelated project policy or silently select a writer. Disabling it preserves records and independent operation. Keep the shared skill kit, consumer policy, MASK runtime and Hub service within their respective ownership boundaries.

### Decide what deserves to run

Use the [rollout checks](assets/spec-driven-development-toolkit/ROLLOUT.md) to compare private deployment candidates on reachability, access isolation, restore, support cost and measured footprint. Choose a local two-worktree pilot first. For a remote trial prefer an isolated service behind an already approved private route only if client access is narrow and backup recovery is proven. Otherwise evaluate an isolated hosted pilot or stay local. A remote endpoint is not a prerequisite for local usefulness. Do not enroll users or deploy from this pack.

## Decision

Offer a cohesive opt-in preset. Keep service access and review permissions separate. Exact hosting, enrolled roles, lifecycle retention and a production cutover remain [open](assets/spec-driven-development-toolkit/DECISIONS.md#open-frontier-and-explicit-deferrals). A documented no-go is a useful outcome.

## Acceptance

- **RFC-ASK-0033-AC01** — Run the two-worker exercise end to end and reconstruct its accepted and pending facts from fresh clients. No main-branch bookkeeping commit, stale finish or missing handback is tolerated.
- **RFC-ASK-0033-AC02** — Install each core alone, then compose and remove the preset. An unavailable optional adapter does not break unrelated operations. An incompatible required record blocks only its action.
- **RFC-ASK-0033-AC03** — Rehearse a restore and reverse export. Record measured costs and a reasoned placement or no-go decision with outstanding owner choices. Real access, endpoints and live writer selection remain unchanged.

## Work and implementation handoff

- [ASK-0189](../issues/30-in-progress/ASK-0189-pilot.md) · Demonstrate a two-worker handoff without chat
- [ASK-0190](../issues/10-backlog/ASK-0190-preset.md) · Compose and remove the optional toolkit preset
- [ASK-0191](../issues/10-backlog/ASK-0191-placement.md) · Give the owner a measured placement and recovery decision
- [ASK-0192](../issues/10-backlog/ASK-0192-close-adoption.md) · Closeout

Use the [canonical milestone plan](plans/spec-driven-development-toolkit/milestone-plan.json) and [implementation entrypoint](assets/spec-driven-development-toolkit/IMPLEMENTATION_PROMPT.md). See [decisions and readiness](assets/spec-driven-development-toolkit/DECISIONS.md) before selecting work.
