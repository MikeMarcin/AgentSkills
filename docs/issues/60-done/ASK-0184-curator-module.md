---
schema: "implement-rfc.card.v1"
id: "ASK-0184"
title: "Enable curation for configured files without requiring a handbook"
status: "Done"
rfcs: ["RFC-ASK-0032"]
depends_on: ["ASK-0176"]
metadata: {"criterion_coverage":["RFC-ASK-0032-AC01"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0032-AC01","outcome":"pass","revision":"dbd109f4bddf1f3b96644abcae7849cf97852016","evidence":{"kind":"observation","detail":"test_curator.test_projection returned stable descriptors with no scaffold, added a read-only producer export and compared all original bytes. Standalone AgentDocs installation tests run without importing Curator."}}]
---

# Enable curation for configured files without requiring a handbook

[Curate guidance and retrieve sealed evidence](../../rfcs/RFC-ASK-0032-curator.md#acceptance) · [curation](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#curation) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own optional loading, namespaced configuration and the normalized input descriptor. Provide a plain path reader first and a read-only review export reader.

**Required criteria** — RFC-ASK-0032-AC01.

**Verify** — Run with the module absent, with a bare directory of ordinary records and with a review export. Uninstall the extra and compare core behavior and input hashes.

**Back out** — Disable only the module. Keep original documents, review records and optional module configuration under consumer control.
