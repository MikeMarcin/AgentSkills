---
schema: implement-rfc.card.v1
id: ASK-0160
title: Review and streamline the canonical skill library
status: "In Progress"
rfcs: []
depends_on: []
metadata: {"baseline":"74029cde11a5d3368ad40843fde281e6502bcfea","reservation":"docs/issues/_reservations/ASK-0160--ASK-0160--e09af654caba.json","strategy":"direct","mandate_revision":2}
---

# Review and streamline the canonical skill library

Review every catalog entry for value beyond ordinary model behavior. Decide
which to retire, rewrite or update, then make the changes in the source library.
Preserve consumer compatibility, evidence requirements, approval boundaries
and third-party notices. Live deployment and consumer changes are outside scope.

- AC1. Record a decision and rationale per skill, including any retirement impact.
- AC2. Reduce discovery and task reading. Measure against the baseline, check
  common paths and keep specialized procedures and helpers reachable.
- AC3. Verify package, workflow and catalog integrity, including disposable
  consumers and the public MASK command paths. Record limitations.

The owner requested evals for every retained skill and asked to keep live
import details off ordinary RFC execution paths.

- AC4. Provide behavioral and discovery evals for each current catalog ID.
  Check coverage and scoring, including failures, without deploying test data.
- AC5. Keep RFC intake conditional. Distinguish import-only from execution
  and verify the cost of resuming an adopted plan.
