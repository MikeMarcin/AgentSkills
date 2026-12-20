---
schema: "implement-rfc.card.v1"
id: "ASK-0205"
title: "Preserve the performance through an editable revision"
status: "Done"
rfcs: ["RFC-ASK-0035"]
depends_on: ["ASK-0204"]
metadata: {"primary":["AC04"],"milestone_plan":{"id":"agentskills-refine-animation-v1","path":"docs/rfcs/plans/agentskills-refine-animation-v1/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0035-AC04","outcome":"pass","revision":"affb67a1f5d99475c75f40659aa600863585518f","evidence":{"kind":"observation","detail":"test_edit.py rebuilt both revisions twice and reopened their controls. Re-evaluation matched every exported key (maximum delta 0 m). The 0.28 m forearm needed a +0.06 m shoulder edit. Both reached the sample-12 marker with the lead support pinned through 16. A changed rest, altered review digest, unreachable solve, copied biped map and missing third support failed. The tripod uses explicit tool and support beats without a wrist chain."}}]
---

# Preserve the performance through an editable revision

## Scope and acceptance

[RFC-ASK-0035](../../rfcs/RFC-ASK-0035-portable-motion.md#acceptance) · AC04 · [Working detail](../../rfcs/assets/agentskills-refine-animation-v1/design/WORKSHEETS.md) · [Plan](../../rfcs/plans/agentskills-refine-animation-v1/milestone-plan.json)

Own the refinement workflow and map, timing, edit, export and review templates. Load the exact receipt from acquisition or independently supplied equivalent evidence.

## Verification

Rebuild a retarget from a fresh directory. Compare source, editable keys and reconstructed contacts. Invalidate the map on a rest-pose change. Replace a biped with a noncorresponding mechanism and require explicit hand-authored beats instead of guessed joints.

## Evidence to return

Return the versioned operation chain, normalized re-evaluation deltas and the declared hand-keyed exceptions.
