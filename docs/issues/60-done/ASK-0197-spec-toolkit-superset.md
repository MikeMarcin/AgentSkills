---
schema: "implement-rfc.card.v1"
id: "ASK-0197"
title: "Keep every RFC skill when switching to the specification toolkit"
status: "Done"
rfcs: []
depends_on: []
metadata: {"origin":"ASK-0190","criterion_coverage":["AC01","AC02"]}
acceptance: [{"criterion":"AC01","revision":"fd856a2ed64ba113bb5e3f388ede4d5bb2595f26","outcome":"pass","evidence":{"kind":"observation","detail":"Catalog regression failed on the earlier eight-skill definition and passed with the five unchanged RFC bindings plus six additions. All 12 catalog tests, portable source checks and both entry point and compatibility tests passed. Migration guidance retains implement-rfc."}},{"criterion":"AC02","revision":"fd856a2ed64ba113bb5e3f388ede4d5bb2595f26","outcome":"pass","evidence":{"kind":"observation","detail":"MASK 0.3.0 migrated a standalone RFC installation from eb4066b to cfcb9eb with zero removals and 11 working links after removing the RFC selection. The active issue, counter and settings survived. A separate upgrade from 7872bd9 added only the three missing skills. Both guards found no drift in six live declarations. No station started."}}]
---

# Keep every RFC skill when switching to the specification toolkit

The original preset omitted both grilling skills and remote-station. Make
the toolkit a strict superset while retaining the individual RFC bundle.

## Acceptance

- AC01. Check every RFC binding is present unchanged alongside the six
  specification additions. Document upgrade and removal for existing users.
- AC02. In a disposable MASK project, install the toolkit alongside the RFC
  bundle and remove the RFC contribution. Verify all skills remain available,
  project settings and work survive, and no station starts.
