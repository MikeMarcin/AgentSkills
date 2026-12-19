---
schema: "implement-rfc.card.v1"
id: "DRAFT-0021"
title: "Enable curation for configured files without requiring a handbook"
status: "Backlog"
rfcs: ["RFC-DRAFT-0006"]
depends_on: ["DRAFT-0013"]
metadata: {"criterion_coverage":["RFC-DRAFT-0006-AC01"]}
---

# Enable curation for configured files without requiring a handbook

[Curate guidance and retrieve sealed evidence](../rfcs/RFC-DRAFT-0006-curator.md#acceptance) · [curation](../MILESTONES.md#curation) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own optional loading, namespaced configuration and the normalized input descriptor. Provide a plain path reader first and a read-only review export reader.

**Required criteria** — RFC-DRAFT-0006-AC01.

**Verify** — Run with the module absent, with a bare directory of ordinary records and with a review export. Uninstall the extra and compare core behavior and input hashes.

**Back out** — Disable only the module. Keep original documents, review records and optional module configuration under consumer control.
