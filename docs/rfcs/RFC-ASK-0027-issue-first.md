---
id: "RFC-ASK-0027"
title: "Start with one issue and keep the authored plan"
status: Implementing
metadata: {"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
---

# Start with one issue and keep the authored plan

## Problem and grounded current behavior

A worker who notices a missing validation check should be able to file one useful card in seconds. A proposed change to the validation contract deserves its own review. Making either path generate the entire planning hierarchy would obscure the difference.

The [authoring contract and board](assets/spec-driven-development-toolkit/SOURCE_MAP.md#authoring-and-boards) already permit compact RFCs, empty card relationships and typed milestone plans. Legacy lane reservations can delay filing after a worker discovers another problem. The plan reference already describes adoption, normalization and continuation. Keep those behaviors where they work.

## Proposed behavior and boundaries

**Issue first.** An issue or card names the smallest independently owned outcome someone can verify. Capture a short title, scope, observable check and, when useful, origin and evidence links. A single accountable owner is chosen at claim time. Split unrelated outcomes. A typo with a spelling check needs only a card. A change to how conflicting claims resolve needs a spec. Use an RFC when a proposal needs debate. After adoption, update the current contract in a standing spec. An ADR records the reason for a durable choice.

A pack remains the existing portable import bundle. It may carry only cards, one spec, or connected proposals. Keep multiple apps and libraries as independently identified projects under an umbrella. Preserve legacy prefixes and explicit links. An optional epic groups a deliverable, an initiative can span projects, and neither implies a dependency, inherited permission or automatic completion. An issue can belong to none of them.

**Entry points.** Propose `author-issue` for a single draft or explicit filing and `author-spec` and `implement-spec` as discoverable names for the same underlying author and execution workflows. Keep `author-rfc` and `implement-rfc` as compatible entry points indefinitely. An old RFC invocation retains RFC semantics, arguments, deployment selection, continuation records and project configuration. A new invocation can select a card or standing-spec change without synthesizing an RFC. Report a naming collision and preserve the existing installation. Do not publish a second copy of a skill or silently rename a MASK requirement. Route filing to the [selected backend](RFC-ASK-0034-external-trackers.md). The [shared filing protocol](RFC-ASK-0028-shared-state.md) applies only when chosen. A local draft needs neither.

**Write the plan when grouping matters.** For a sequenced pack, author the canonical JSON with typed work, outcomes, hard dependencies, preferred order, exits and boundaries up front. Generate the view. On explicit intake, take the selected source, remap identifiers, bind to live requirements, adopt the grouping once and resume from that binding. A view, a chat summary and a count of completed cards cannot redefine an exit. If two plans compete, one is invalid, or an adopted fingerprint no longer matches, show the differing sources and halt only affected work. Do not regenerate the supplied plan at execution. A lone card may run directly. Preserve the existing bounded preparation route for truly absent or legacy inputs and retain undecomposed obligations for partial plans.

**Change responsibly.** Record a new finding with its originating issue, observation and suggested disposition even when it warrants no work yet. A new independent follow-up is a new card with its own mandate. Filing it cannot silently add it to a milestone, enlarge the current mandate or reopen Done. For an amendment retain old and proposed sources, reason and evidence, affected criteria, exits and dependencies, obligations carried forward, outstanding candidates and approval boundary. A refinement preserving identity, scope, selectors and exit text can use the existing observational amendment check. Changed requirements or exits need explicit reconciliation under the mandate. Quiesce affected writers, rebind them to the accepted revision and preserve unaffected evidence. Reject stale results against changed obligations.

## Decision

Keep the bespoke workflow and its portable format. Familiar practices from other tools can be adopted individually. Adoption of OpenSpec, Spec Kit, Beads or Jira, a board UI and a mandatory spec-delta language are outside scope. The [name proposal](assets/spec-driven-development-toolkit/DECISIONS.md#decisions) is additive and subject to a collision check.

## Acceptance

- **RFC-ASK-0027-AC01** — File and retrieve one independently testable card with empty relationships and no pack. A second project keeps its existing ID. Grouping or ungrouping changes no eligibility.
- **RFC-ASK-0027-AC02** — Invoke both name pairs in an existing consumer. Compare the selected source, authority and continuation. The individual issue path creates no RFC and a name collision overwrites nothing.
- **RFC-ASK-0027-AC03** — Round-trip a sequenced bundle through a typed remap and restart. The same group, exits and unmet items return. A damaged or ambiguous supplied plan fails visibly without replacement.
- **RFC-ASK-0027-AC04** — Compare a newly discovered follow-up, an evidence-backed compatible refinement and a changed exit. Only an authorized revision changes bound work, and a stale candidate stays attached to its original obligation.

## Work and implementation handoff

- [ASK-0164](../issues/30-in-progress/ASK-0164-single-issue.md) · File one verifiable outcome without a pack
- [ASK-0165](../issues/10-backlog/ASK-0165-spec-entry.md) · Resume the same authored work under both command names
- [ASK-0166](../issues/10-backlog/ASK-0166-amend.md) · Reconcile a finding without expanding active scope
- [ASK-0167](../issues/10-backlog/ASK-0167-close-issue-first.md) · Closeout

Use the [canonical milestone plan](plans/spec-driven-development-toolkit/milestone-plan.json) and [implementation entrypoint](assets/spec-driven-development-toolkit/IMPLEMENTATION_PROMPT.md). See [decisions and readiness](assets/spec-driven-development-toolkit/DECISIONS.md) before selecting work.
