---
schema: "implement-rfc.card.v1"
id: "ASK-0164"
title: "File one verifiable outcome without a pack"
status: "Done"
rfcs: ["RFC-ASK-0027"]
depends_on: []
metadata: {"criterion_coverage":["RFC-ASK-0027-AC01"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0027-AC01","outcome":"pass","revision":"b881e0b3bb93302b846b5d2c165b92fe266d7f33","evidence":{"kind":"observation","detail":"test_filing.Filing.test_native_round_trip filed and rediscovered the same independent Markdown through linked Git boards APP, LIB and private PRS. Removing epic metadata preserved empty dependencies. Changed bytes conflicted and a distinct UUID with the same title reserved a different ID."}}]
---

# File one verifiable outcome without a pack

[Start with one issue and keep the authored plan](../../rfcs/RFC-ASK-0027-issue-first.md#acceptance) · [two-workers](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#two-workers) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own the individual issue form, local draft and optional filing action. Preserve empty relationships, origin and scope. Keep reservation logic behind the filing interface.

**Required criteria** — RFC-ASK-0027-AC01.

**Verify** — Create a card for one broken link. Fetch it by ID and find the Markdown by text. Repeat under a second project with the same numeric suffix. Add and remove an epic without changing who may claim it.

**Back out** — Keep the draft and remove the optional filing binding. No group or spec is required.
