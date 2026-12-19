---
id: "RFC-ASK-0029"
title: "Bring exact revisions to a human and recover the decision"
status: Implementing
metadata: {"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
---

# Bring exact revisions to a human and recover the decision

## Problem and grounded current behavior

A reviewer should receive a short decision with the relevant artifact when a choice matters. Weeks later, another worker should find what the person actually saw, including rejected and never-landed changes, without trying to locate a particular chat.

The [saved producer](assets/spec-driven-development-toolkit/SOURCE_MAP.md#attended-review) already validates sessions, candidate fingerprints and preparation, accepts partial decisions and distinguishes a handback from a verdict. A later Hub proposal describes a registry and origins, plus a possible hosted mode. The deployment and current Hub implementation were unavailable for inspection. Preserve the working producer boundary and test compatibility before extending it.

## Proposed behavior and boundaries

### A useful interruption

Allow a standalone producer to publish a review without a planner, tracker, card, chat ID or AgentDocs installation. At a genuine design fork, an attended acceptance criterion or a consequential scope change, send the human one bounded request through a configured private destination. Include the decision, recommendation, alternatives or tradeoff, impact of delay, exact candidate, evidence, and action link or offline packet. Batch related choices only. Deduplicate by recipient, decision and revision. A transport failure leaves an actionable local pending record and a retry option. Sending, opening and timing out are never human decisions. Do not interrupt for each automated test. Keep unrelated work running.

Pin a logical review, session, candidate ID, revision, criteria, immutable source or build identity, rendered material and evidence digests. For uncommitted work capture the base plus a content-identified patch or artifact and mark the working state. A branch name or screenshot alone cannot establish the source revision. Protect required resources until explicit release. Relevant changes invalidate unanswered candidates and require a new revision. Unrelated HEAD movement alone does not. Keep prior decisions visible against the old revision.

### Decide and hand back

The selected review origin owns decisions. A pre-existing hosted implementation, if authorized and available, may be the designated authority for one review. Never have two simultaneous writers for the same revision. Bind permissions to the specific project and review. Publish only explicitly selected evidence. The user may approve, reject, choose options, leave a note, skip, withdraw or pause. Preserve attribution, order and supersession. A correction before handback appends history. Skip, observation and pause leave an item undecided. Reject a stale fingerprint, wrong audience or conflicting replay with the same decision ID. A deliberate correction uses a fresh ID.

Freeze one exact snapshot on explicit handback, including pending items, attribution, decisions, media references and the event boundary. Preserve the producer's supported searchable JSON and validate it with the actual reader. Where fields cannot travel in the legacy format, use a versioned companion receipt linked by digest. Do not silently redefine historic payloads. A subsequent correction or new candidate produces a new linked snapshot. Supersede the prior eligibility without erasing the historical verdict.

Return a durable receipt to the bound origin. Persist a pending delivery before transport, deduplicate by origin, review, revision, snapshot and digest, verify and write at the destination, then acknowledge. A crash after writing but before acknowledgement must rediscover the same bytes. A wrong binding, missing material or conflicting newer result requires reconciliation. A direct local session can complete this without a network. Offline export and import must enforce the same candidate checks. An optional tracker adapter may attach a verified receipt to an eligible current binding. It cannot mint a verdict, merge code, impersonate the original worker or turn pending work into Done.

### Retrieve later

Index only authorized review records by subject, text, time, outcome, source revision, workload and optional item link. Support a fresh session with no original chat or item ID. Return a stable record link, the exact reviewed artifact or a clear missing-evidence indication, relevant findings and supersession. Distinguish observed measurement, human verdict, delivery, commit and verified landing as independent facts. Unlanded work remains searchable. A missing search index can be rebuilt from records. A missing tracker cannot disable publication, decisions, handback or search. Restrict projected search results and evidence to the caller's access.

## Decision

Reuse Attended Review's existing preparation and handback paths. Start with a private local inbox and a human-opened packet. A shared Hub deployment and new reviewer delegation policy are outside the first pilot. A stable link must remain useful even if no service is running when the person follows up.

## Acceptance

- **RFC-ASK-0029-AC01** — From a standalone checkout publish one decision twice and a new revision once. A person receives one actionable request per revision. Unavailable delivery remains pending. No tracker or chat polling is needed.
- **RFC-ASK-0029-AC02** — Decide one of two candidates and pause. Reject a stale decision, keep the other pending, preserve a correction and verify the reviewed bytes even when the work is uncommitted.
- **RFC-ASK-0029-AC03** — Freeze and deliver the exact snapshot. Drop the acknowledgement, retry after restart and read one equivalent result through the supported history reader. A conflicting destination remains unchanged.
- **RFC-ASK-0029-AC04** — Search by topic from a new session with no card or chat. Find the unlanded result, its superseded predecessor and actual evidence. A different project's user cannot see them. No inferred landing appears.

## Work and implementation handoff

- [ASK-0173](../issues/30-in-progress/ASK-0173-review.md) · Put an exact candidate in a human decision inbox
- [ASK-0174](../issues/10-backlog/ASK-0174-handback.md) · Recover and search a handback from a fresh session
- [ASK-0175](../issues/10-backlog/ASK-0175-close-attended-review.md) · Closeout

Use the [canonical milestone plan](plans/spec-driven-development-toolkit/milestone-plan.json) and [implementation entrypoint](assets/spec-driven-development-toolkit/IMPLEMENTATION_PROMPT.md). See [decisions and readiness](assets/spec-driven-development-toolkit/DECISIONS.md) before selecting work.
