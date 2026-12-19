---
schema: "implement-rfc.card.v1"
id: "DRAFT-0024"
title: "Prove a record can leave the working tree and return intact"
status: "Backlog"
rfcs: ["RFC-DRAFT-0006"]
depends_on: ["DRAFT-0022","DRAFT-0023"]
metadata: {"criterion_coverage":["RFC-DRAFT-0006-AC05"]}
---

# Prove a record can leave the working tree and return intact

[Curate guidance and retrieve sealed evidence](../rfcs/RFC-DRAFT-0006-curator.md#acceptance) · [history](../MILESTONES.md#history) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own eligibility preview, grace, restore verification and a separate removal diff. Protect pending handbacks, unresolved links and later edits.

**Required criteria** — RFC-DRAFT-0006-AC05.

**Verify** — Use a disposable fixture and simulated grace clock. Force a partial fetch, edit one source and break a reference. Each must stop removal. Restore after a successful controlled retirement and compare paths and hashes. Check ordinary search before and after.

**Back out** — Recover into an empty destination first. Restore only unchanged or absent destinations through review. Do not overwrite a divergent file.
