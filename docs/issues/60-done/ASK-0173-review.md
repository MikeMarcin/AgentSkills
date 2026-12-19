---
schema: "implement-rfc.card.v1"
id: "ASK-0173"
title: "Put an exact candidate in a human decision inbox"
status: "Done"
rfcs: ["RFC-ASK-0029"]
depends_on: []
metadata: {"criterion_coverage":["RFC-ASK-0029-AC01","RFC-ASK-0029-AC02"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0029-AC01","outcome":"pass","revision":"cf90a7aeb5a0311157e894b67eed768467ca7bd5","evidence":{"kind":"observation","detail":"test_review_inbox.Inbox.test_notifications verified one private request per revision, durable retry, partial responses, stale and conflicting decision refusal, correction, pause and selective replacement. Synthetic intake exercises producer behavior. Genuine human handback remains a separate pilot and closeout obligation."}},{"criterion":"RFC-ASK-0029-AC02","outcome":"pass","revision":"cf90a7aeb5a0311157e894b67eed768467ca7bd5","evidence":{"kind":"observation","detail":"test_review_inbox.Inbox.test_notifications verified one private request per revision, durable retry, partial responses, stale and conflicting decision refusal, correction, pause and selective replacement. Synthetic intake exercises producer behavior. Genuine human handback remains a separate pilot and closeout obligation."}}]
---

# Put an exact candidate in a human decision inbox

[Bring exact revisions to a human and recover the decision](../../rfcs/RFC-ASK-0029-attended-review.md#acceptance) · [two-workers](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#two-workers) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own publication, private notification, revision identity and partial decision handling. Preserve existing producer protections and offline intake. Verify the installed producer contract before choosing any adapter.

**Required criteria** — RFC-ASK-0029-AC01, RFC-ASK-0029-AC02.

**Verify** — Use one uncommitted candidate and a second unanswered choice. Interrupt delivery and replay both the same decision and a changed decision. Verify recipient count, immutable material, attribution and selective invalidation.

**Back out** — Turn off delivery and use the protected local review and export path. Preserve pending and superseded choices.
