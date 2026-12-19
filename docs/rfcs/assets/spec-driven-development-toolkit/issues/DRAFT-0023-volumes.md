---
schema: "implement-rfc.card.v1"
id: "DRAFT-0023"
title: "Resolve a stable historical link through a sealed LFS volume"
status: "Backlog"
rfcs: ["RFC-DRAFT-0006"]
depends_on: ["DRAFT-0021"]
metadata: {"criterion_coverage":["RFC-DRAFT-0006-AC03","RFC-DRAFT-0006-AC04"]}
---

# Resolve a stable historical link through a sealed LFS volume

[Curate guidance and retrieve sealed evidence](../rfcs/RFC-DRAFT-0006-curator.md#acceptance) · [history](../MILESTONES.md#history) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own volume formation, catalog, outside-tree retrieval and explicit search. Measure the source corpus and use synthetic routing examples. Keep archive operations disabled by default.

**Required criteria** — RFC-DRAFT-0006-AC03, RFC-DRAFT-0006-AC04.

**Verify** — Exercise the [archive demonstration](../PILOT.md#archive-demonstration) through seal, independent fetch and stable lookup after repack. Inspect a separate payload-skipping checkout with no loose copies. Inject corruption and a missing member. Record coverage and bytes read.

**Back out** — Restore the prior catalog generation. Keep both verified payload generations and all loose originals until retirement is approved.
