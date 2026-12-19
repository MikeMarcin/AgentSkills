---
schema: "implement-rfc.card.v1"
id: "ASK-0200"
title: "Use SDD names for the shared engineering roles"
status: "Done"
rfcs: []
depends_on: []
metadata: {"origin":"SDD role naming follow-up","criterion_coverage":["AC01","AC02","AC03"]}
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"a4dae70a6e2cc353808d0a1c534c3fd98045e1f2","evidence":{"kind":"observation","detail":"Compared all nine roles with 3ec2ffc. Permissions, turn limits, delegation and entrypoints were identical. Routing, profiles and both MASK scope declarations matched after translating the prefix. The portable source passed in both local checkouts."}},{"criterion":"AC02","outcome":"pass","revision":"a4dae70a6e2cc353808d0a1c534c3fd98045e1f2","evidence":{"kind":"observation","detail":"All 208 focused tests passed. These covered old and current role identities, ambiguous usage decisions, legacy addenda, historical orders, migration conflicts, interrupted publication, active assignments and strategy preflight. Native host reload and model serving were outside the test."}},{"criterion":"AC03","outcome":"pass","revision":"a4dae70a6e2cc353808d0a1c534c3fd98045e1f2","evidence":{"kind":"observation","detail":"Public MASK verified clean RFC installation and an upgrade from the RFC bundle at 3ec2ffc to the specification toolkit in temporary consumers. Each provider had exactly nine sdd- files. Both workers inherited the old project constraint once. Project configuration, active card, ID counter and all six guarded live files were unchanged."}}]
---

# Use SDD names for the shared engineering roles

- AC01. Generate and route nine sdd-prefixed roles across providers. Preserve
  each role's delegated authority, strategy and model settings.
- AC02. Honor legacy project constraints, preserve historical usage, returns
  and orders, and guard active assignments and user edits during adoption.
- AC03. Exercise a clean installation and a project upgrade in disposable
  consumers. Keep live selections unchanged.
