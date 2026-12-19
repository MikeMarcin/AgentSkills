---
schema: "implement-rfc.card.v1"
id: "ASK-0186"
title: "Resolve a stable historical link through a sealed LFS volume"
status: "In Progress"
rfcs: ["RFC-ASK-0032"]
depends_on: ["ASK-0184"]
metadata: {"criterion_coverage":["RFC-ASK-0032-AC03","RFC-ASK-0032-AC04"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
---

# Resolve a stable historical link through a sealed LFS volume

[Curate guidance and retrieve sealed evidence](../../rfcs/RFC-ASK-0032-curator.md#acceptance) · [history](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#history) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own volume formation, catalog, outside-tree retrieval and explicit search. Measure the source corpus and use synthetic routing examples. Keep archive operations disabled by default.

**Required criteria** — RFC-ASK-0032-AC03, RFC-ASK-0032-AC04.

**Verify** — Exercise the [archive demonstration](../../rfcs/assets/spec-driven-development-toolkit/PILOT.md#archive-demonstration) through seal, independent fetch and stable lookup after repack. Inspect a separate payload-skipping checkout with no loose copies. Inject corruption and a missing member. Record coverage and bytes read.

**Back out** — Restore the prior catalog generation. Keep both verified payload generations and all loose originals until retirement is approved.
