---
schema: "implement-rfc.card.v1"
id: "DRAFT-0031"
title: "Preserve mapped work and recovery on the external path"
status: "Backlog"
rfcs: ["RFC-DRAFT-0008"]
depends_on: ["DRAFT-0030"]
metadata: {"criterion_coverage":["RFC-DRAFT-0008-AC02","RFC-DRAFT-0008-AC03"]}
---

# Preserve mapped work and recovery on the external path

[Keep the existing external tracker and report its real capabilities](../rfcs/RFC-DRAFT-0008-external-trackers.md#acceptance) · [external-compatibility](../MILESTONES.md#external-compatibility) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own the per-provider compatibility fixtures, private ID map, supported import and export and paired Git recovery. Preserve current provider-native workflows.

**Required criteria** — RFC-DRAFT-0008-AC02, RFC-DRAFT-0008-AC03.

**Verify** — Run [round trips](../TRACKERS.md#identity-and-workflow-round-trips) including a single issue, a duplicate title, a blocked prerequisite and an interrupted return. Inspect both repositories and a restricted export.

**Back out** — Stop at the last verified provider receipt. Restore mappings from the retained import source and audit the destination before resuming. Leave external records in place.
