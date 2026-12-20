---
id: "RFC-ASK-0035"
title: "Find a permitted performance and refine it into a reviewable action"
status: "Auto-Verified"
metadata: {"milestone_plan":{"id":"agentskills-refine-animation-v1","path":"docs/rfcs/plans/agentskills-refine-animation-v1/milestone-plan.json"}}
---

# Find a permitted performance and refine it into a reviewable action

## Problem and grounded current behavior

A clip called “reach” could be a left-handed grab, a full-body lunge or an unusable source for a team. An artist needs to know which motion matches the intent, which rights travel with it and whether the resulting change looks better on the target. Michael asked for the acquisition pattern used for audio and a generic way to improve character animation.

[Archived repository rules](assets/agentskills-refine-animation-v1/SOURCE_MAP.md) place portable skill payloads in AgentSkills and project-specific facts at the consumer. The available audio acquisition proposal starts from a cue, searches narrowly, qualifies exact inputs and preserves a reproducible selection. Its platform rules do not generalize. No current checkout, preexisting animation package or deployed catalog is assumed.

## Proposed behavior and boundaries

### Two skills with one boundary

Create independent `skills/acquire-animation` and `skills/refine-animation` packages under the current portable convention. Use matching single-line name and description frontmatter, short instructions, package-local supporting material and focused tests. Keep the canonical exchange definition with acquisition and distribute a version-pinned reference or generated identical copy for standalone refinement. Do not hand-maintain two schemas. A refinement run can consume a valid supplied receipt without invoking acquisition again.

[Animation exchange 1.0](assets/agentskills-refine-animation-v1/contract/INTERFACE.md) owns the handoff. Each consumer supplies its own scoped profile and either an approved adapter, a bounded listing or a private file. Neither package requires a network service, account, paid model, particular game, storage device, DCC or installed review service. Read explicit consumer configuration relative to that consumer, locate bundled assets relative to the resolved package and never discover a project by walking up from a shared link. Do not migrate or deploy consumers in this scope.

### Acquire the performance

Start with the action brief, eligibility and audience. Search locally or accept supplied records. Explain promising matches and material mismatches, including contact confidence and source timing. A missing provider, absent catalog and a true empty result produce different diagnostics. Only the operator-authorized adapter may fetch or stage a specific source. A public listing may remain a lead. Tie immutable source, take, preview and grant evidence together without storing private paths. Recheck exact staged bytes, grants and provenance before refinement. Keep review, shared storage, publication and version-control permissions independent.

### Refine the action

Use the [working sheets](assets/agentskills-refine-animation-v1/design/WORKSHEETS.md). Compare intent and phase timing before mapping joints. Retarget a compatible action, or hand-key from cleared live observation when the rig or style needs different mechanics. Reference footage is optional. Consent and a separate transfer decision precede hosted processing. Preserve the original, intermediate solve, editable controls, recipe, export and matching comparison evidence. No automatic purchase, upload, publication, policy override, training or asset admission.

Keep changes attributable. A mechanically accurate contact can still feel weak. Request a human assessment of anticipation, weight shift, silhouette and recovery at normal viewing size. Record an explicit verdict only on the reviewed revision. Unavailable proof, an abstention or a changed artifact keeps that decision pending.

### Prove portability without a consumer

Run the [synthetic course](assets/agentskills-refine-animation-v1/design/SYNTHETIC-COURSE.md) under two disposable consumer contexts through shared links. Demonstrate a lawful selection, a reproducible retarget, a shape-incompatible hand-key route and a review packet with no product files. Publish the verified contract identity to the adopting owner only under a separate mandate. This draft authorizes no deployment.

## Acceptance

- **RFC-ASK-0035-AC01** Both packages validate under the repository’s current conventions, resolve their own assets through managed links and keep two simultaneous consumer contexts separate. Missing context never selects another consumer.
- **RFC-ASK-0035-AC02** The versioned records round-trip across a bounded listing and a configurable adapter with the same ordered shortlist. Incompatible versions, incomplete coverage and invalid selectors are distinguished.
- **RFC-ASK-0035-AC03** Acquisition stages only the explicitly selected permitted take with exact provenance. Negative fixtures for rights, privacy, digest, expiry and proxy substitution cannot obtain usable staged bytes.
- **RFC-ASK-0035-AC04** Refinement preserves a recoverable source and editable variant, reproduces the named contacts after retarget and switches to a documented hand-keyed alternative for an incompatible limb layout.
- **RFC-ASK-0035-AC05** A matched comparison exposes a deliberately bad plant and event offset independently. A stale verdict or preview-only result cannot qualify a higher tier. The synthetic consumer exercise produces a revisioned exchange handoff without network or project dependencies.

## Proposed delivery

[Plan](plans/agentskills-refine-animation-v1/milestone-plan.json) · [Decision record](assets/agentskills-refine-animation-v1/DECISIONS.md) · [Package isolation](../issues/60-done/ASK-0202-packages.md) · [Exchange](../issues/60-done/ASK-0203-exchange.md) · [Acquisition](../issues/60-done/ASK-0204-acquire.md) · [Refinement](../issues/60-done/ASK-0205-refine.md) · [Synthetic proof](../issues/60-done/ASK-0206-course.md) · [Closeout](../issues/60-done/ASK-0207-close.md)

## Execution

The owner authorized direct implementation, main integration and a push
of the full history including the original packet. Both skills passed the
[portable acceptance checks](../issues/60-done/ASK-0207-close.md)
at `6572f07539f74140c42ddf720d4eae7dc7c553d0` on main. The synthetic
review remains pending by design. This verification covers neither a live
consumer rollout nor a human preference.
