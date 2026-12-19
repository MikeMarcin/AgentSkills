# Decisions and readiness

## Scope and provenance

Private, unadopted draft 1, 19 December 2026. The request calls for an RFC pack for a spec-driven development toolkit. Later direction delegated Curator packaging to the author and explicitly required preserving external tracker functionality. The [source map](SOURCE_MAP.md) distinguishes dated implementation, older proposals and examples. No live proposal has been amended.

## Decisions

The status column distinguishes supplied direction from design choices made for this draft. Each link points to the controlling behavior and its acceptance. Each RFC links to the affected cards. [The index](INDEX.md) groups them by milestone.

| Decision | Requirement | Status and actual answer | Reason and consequence | Affected work |
|---|---|---|---|---|
| D1 · Use the smallest useful form | [Issue first](rfcs/RFC-DRAFT-0001-issue-first.md#acceptance) | Settled direction. Keep the bespoke toolkit and first-class cards. An RFC is optional | A small fix can start immediately. Add a contract, debate or bundle only when useful | two-workers, compatible-intake |
| D2 · Names and continuity | [Entry points](rfcs/RFC-DRAFT-0001-issue-first.md#proposed-behavior-and-boundaries) | Proposed. Add author-issue, author-spec and implement-spec, preserve both RFC entry points | Avoid invalidating scripts, MASK declarations or running continuations. Verify collisions first | compatible-intake, depends on D1 |
| D3 · Authored grouping | [Plan and amendment](rfcs/RFC-DRAFT-0001-issue-first.md#acceptance) | Settled direction. Seed execution up front and permit evidence-backed follow-ups | No runtime replacement of a valid plan. A finding does not confer implementation scope | compatible-intake and the [plan](milestone-plan.json) |
| D4 · Preserve other trackers | [Tracker contract](rfcs/RFC-DRAFT-0008-external-trackers.md#acceptance) | Explicit user requirement. Maintain existing external tracker functionality. Specific extra providers were not named | Project and personal Git modes must continue without a new service. Preserve additional installed paths and report their actual guarantees | external-compatibility, adoption-rehearsal |
| D5 · Choose one live writer | [Shared coordination](rfcs/RFC-DRAFT-0002-shared-state.md#acceptance) | Settled direction on Git bodies and one live authority. Proposed SQLite API only for explicit opt-in | Existing trackers keep their writer. Opted-in projects gain transactional allocation, fresh claims and stable Git locators. No dual write | two-workers, compatible-intake, constrained by D4 |
| D6 · Bring decisions to the person | [Attended Review](rfcs/RFC-DRAFT-0003-attended-review.md#acceptance) | Settled direction on standalone review. Proposed immutable snapshots and corrected-verdict handling | Preserve reviewed material and unresolved choices even without a tracker. Adapter eligibility depends on exact evidence | two-workers, D5 consumes a receipt only |
| D7 · Install AgentDocs alone | [Guidance](rfcs/RFC-DRAFT-0004-agentdocs.md#acceptance) | Explicit user requirement. Export the tool and keep project content local | Use a small standalone core and optional profiles. Review the current contract in Markdown beside the change | guidance |
| D8 · Locate Curator | [ADR](ADR.md) and [module](rfcs/RFC-DRAFT-0006-curator.md#acceptance) | Selection delegated to author. Draft chooses an optional AgentDocs module | Reuse roots and provenance, keep ordinary installs small, read other record types through configuration. Extraction triggers are recorded in the ADR | curation, history, depends on D7 |
| D9 · Preserve experiments | [Improvement](rfcs/RFC-DRAFT-0005-improvement.md#acceptance) | Settled direction. Distinguish discovery from optimization and retain applicable wins and losses. TPP remains an anecdote only | A useful result can exist without a commit. Stop conditions and explicit retest triggers constrain future work | learning, optional input to D8 |
| D10 · Archive by evidence | [History](rfcs/RFC-DRAFT-0006-curator.md#seal-immutable-volumes) | Settled direction for compressed LFS volumes and intentional search. Codec remains proposed | Compare 7z with an available alternative in a controlled fixture. Verify links and restoration before retirement | history, depends on D8 |
| D11 · Compose and rehearse | [Adoption](rfcs/RFC-DRAFT-0007-adoption.md#acceptance) | Proposed. Begin locally with two worktrees. Package selection remains optional | Demonstrate real boundaries and a route back before choosing a remote pilot | two-workers, adoption-rehearsal, depends on D4–D10 |

## Open frontier and explicit deferrals

| Question or limit | Proposed handling now | What stays unready |
|---|---|---|
| Which project and operators would own the first remote endpoint, and what access may they grant? | Use a local fixture. Compare isolated NAS/private routing and an isolated hosted option against measured recovery and operating cost | Remote enrollment, permissions, external deployment and any real writer switch |
| Which history can leave a real working tree, after what grace period and under what access, backup and retention rules? | Preview only outside a disposable rehearsal. Require scoped owner policy and verified restoration before removal | Real removal or retention changes. The synthetic archive demonstration can proceed independently |
| What other tracker integrations, if any, exist in the selected current installation? | Resolve from deployed configuration, help, sources, tests and supported round trips. Treat this as a factual check. Never guess a provider | Any unsupported or unverified provider change. Existing behavior must be retained |
| What is the current producer and Hub reader contract? | Inspect installed sources before extending. Preserve pass-through and existing exports. Use a local human session for the first scenario | Hosted protocol changes or delegation of reviewer permissions |

**Explicitly deferred.** A general board UI, distributed synchronization, new external providers, vector search, secondary cold storage, independent Curator distribution and production-scale rollout are outside this proposal. Internal library choice and codec parameters may be selected from measured fixture results. No deferred option is a prerequisite for a single issue or local guidance.

## Checks and confirmation

1. **Structural validity.** The [draft receipt](DRAFT-CHECKS.json) records exact command results and limits. The original offline validator and renderer, both card and plan schemas, raw discovery and check in project and personal modes, fixture board and documentation CLIs, graph, link and remap checks cover this draft. The supplied public CLI has no whole-pack import dry run. Live references, target-only adoption and semantic coverage remain unchecked.
2. **Design readiness.** The defined behavior is decomposed across eight milestones. The isolated two-worker, external compatibility, guidance and learning groups have no hard milestone prerequisites. Use the later groups in the order constrained by the [plan](milestone-plan.json). The open items above block only the affected real-world decisions. Complete decomposition does not certify any provider or implementation.
3. **Confirmation.** The recorded direction covers the requested draft, independent AgentDocs, delegated packaging choice and tracker compatibility. There is no recorded user approval of this revision's detailed contracts, host or operating policy. No blanket authoring approval step is added.
4. **Execution eligibility.** Unevaluated. The consumer must determine live mappings, actor authority, active writers, dependencies, baseline and evidence when actually authorized. All proposal cards remain Backlog. No implementation exit or user decision is claimed by these checks.

## Continuation

Start at [the entrypoint](IMPLEMENTATION_PROMPT.md). Recover the chosen consumer and existing tracker mode first. For a revision, update only the affected requirements, acceptance, cards and typed plan. Regenerate the view and repeat the checks. After adoption use a separately reviewed amendment with exact source and active-writer reconciliation.
