---
schema: "implement-rfc.card.v1"
id: "ASK-0204"
title: "Stage one permitted take with provenance"
status: "Done"
rfcs: ["RFC-ASK-0035"]
depends_on: ["ASK-0203"]
metadata: {"primary":["AC03"],"milestone_plan":{"id":"agentskills-refine-animation-v1","path":"docs/rfcs/plans/agentskills-refine-animation-v1/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0035-AC03","outcome":"pass","revision":"09d402f1e3d664d020275480c134c855abe9483a","evidence":{"kind":"observation","detail":"Eight cases passed in acquire-animation/tests including both linked searches. A single step-01 read produced a pending original and a private digest-bound receipt. Missing consent, denied or expired sharing, changed scope, snapshot and selection refused without reads. Proxy and changed-byte controls preserved the preceding file. Standalone reopen refused altered evidence and revoked sharing. The direct checkpoint allowed continuation."}}]
---

# Stage one permitted take with provenance

## Scope and acceptance

[RFC-ASK-0035](../../rfcs/RFC-ASK-0035-portable-motion.md#acceptance) · AC03 · [Working detail](../../rfcs/assets/agentskills-refine-animation-v1/design/WORKSHEETS.md) · [Plan](../../rfcs/plans/agentskills-refine-animation-v1/milestone-plan.json)

Own the acquisition workflow, grant matrix, scoped staging receipt and operator fallback. Keep current authority with the consumer.

## Verification

Use owned fixture bytes. Record lookup order, skipped alternatives and reads. Stage only one permitted original. Repeat with a proxy, changed byte, absent consent, revoked sharing grant and expired receipt. Verify denied actions cannot read a restricted source or install a new file.

## Evidence to return

Return the successful pending receipt, operation-specific refusal records and a privacy scan of outputs. No credentials or private paths.
