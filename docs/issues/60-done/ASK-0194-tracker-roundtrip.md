---
schema: "implement-rfc.card.v1"
id: "ASK-0194"
title: "Preserve mapped work and recovery on the external path"
status: "Done"
rfcs: ["RFC-ASK-0034"]
depends_on: ["ASK-0193"]
metadata: {"criterion_coverage":["RFC-ASK-0034-AC02","RFC-ASK-0034-AC03"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0034-AC02","outcome":"pass","revision":"4139ae022c7c541a934fcbb288d53a72531b5d35","evidence":{"kind":"observation","detail":"49 source tests passed including test_personal_lifecycle_public, test_milestone_public and test_filing. Paired commit recovery preserved source isolation. Private filing retries reused native receipts, duplicate titles did not. Git has no generic exporter. The installed standalone milestone test lacked the repository fixture and passed from source."}},{"criterion":"RFC-ASK-0034-AC03","outcome":"pass","revision":"4139ae022c7c541a934fcbb288d53a72531b5d35","evidence":{"kind":"observation","detail":"49 source tests passed including test_personal_lifecycle_public, test_milestone_public and test_filing. Paired commit recovery preserved source isolation. Private filing retries reused native receipts, duplicate titles did not. Git has no generic exporter. The installed standalone milestone test lacked the repository fixture and passed from source."}}]
---

# Preserve mapped work and recovery on the external path

[Keep the existing external tracker and report its real capabilities](../../rfcs/RFC-ASK-0034-external-trackers.md#acceptance) · [external-compatibility](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#external-compatibility) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own the per-provider compatibility fixtures, private ID map, supported import and export and paired Git recovery. Preserve current provider-native workflows.

**Required criteria** — RFC-ASK-0034-AC02, RFC-ASK-0034-AC03.

**Verify** — Run [round trips](../../rfcs/assets/spec-driven-development-toolkit/TRACKERS.md#identity-and-workflow-round-trips) including a single issue, a duplicate title, a blocked prerequisite and an interrupted return. Inspect both repositories and a restricted export.

**Back out** — Stop at the last verified provider receipt. Restore mappings from the retained import source and audit the destination before resuming. Leave external records in place.
