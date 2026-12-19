---
schema: "implement-rfc.card.v1"
id: "ASK-0186"
title: "Resolve a stable historical link through a sealed LFS volume"
status: "Done"
rfcs: ["RFC-ASK-0032"]
depends_on: ["ASK-0184"]
metadata: {"criterion_coverage":["RFC-ASK-0032-AC03","RFC-ASK-0032-AC04"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0032-AC03","outcome":"pass","revision":"c9f374fff0e535af9fcfcc99de3c84037f87906a","evidence":{"kind":"observation","detail":"test_history.test_search and test_unsafe used private LFS and a payload-skipping reader. Period, size and access split four volumes, repack made three. Workload, exact key and original alias resolved exact bytes. Unsafe and corrupt inputs failed. Scoped scratch reader fixed the initial local-transfer override failure."}},{"criterion":"RFC-ASK-0032-AC04","outcome":"pass","revision":"c9f374fff0e535af9fcfcc99de3c84037f87906a","evidence":{"kind":"observation","detail":"test_history.test_search and test_unsafe used private LFS and a payload-skipping reader. Period, size and access split four volumes, repack made three. Workload, exact key and original alias resolved exact bytes. Unsafe and corrupt inputs failed. Scoped scratch reader fixed the initial local-transfer override failure."}}]
---

# Resolve a stable historical link through a sealed LFS volume

[Curate guidance and retrieve sealed evidence](../../rfcs/RFC-ASK-0032-curator.md#acceptance) · [history](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#history) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own volume formation, catalog, outside-tree retrieval and explicit search. Measure the source corpus and use synthetic routing examples. Keep archive operations disabled by default.

**Required criteria** — RFC-ASK-0032-AC03, RFC-ASK-0032-AC04.

**Verify** — Exercise the [archive demonstration](../../rfcs/assets/spec-driven-development-toolkit/PILOT.md#archive-demonstration) through seal, independent fetch and stable lookup after repack. Inspect a separate payload-skipping checkout with no loose copies. Inject corruption and a missing member. Record coverage and bytes read.

**Back out** — Restore the prior catalog generation. Keep both verified payload generations and all loose originals until retirement is approved.
