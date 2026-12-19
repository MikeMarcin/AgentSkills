---
schema: "implement-rfc.card.v1"
id: "DRAFT-0027"
title: "Compose and remove the optional toolkit preset"
status: "Backlog"
rfcs: ["RFC-DRAFT-0007"]
depends_on: ["DRAFT-0004","DRAFT-0009","DRAFT-0012","DRAFT-0016","DRAFT-0020","DRAFT-0025","DRAFT-0026","DRAFT-0033"]
metadata: {"criterion_coverage":["RFC-DRAFT-0007-AC02"]}
---

# Compose and remove the optional toolkit preset

[Qualify the toolkit in stages and preserve a way back](../rfcs/RFC-DRAFT-0007-adoption.md#acceptance) · [adoption-rehearsal](../MILESTONES.md#adoption-rehearsal) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own capability discovery, version checks, opt-in adapters and removable preset wiring. Keep private parameters in consumer configuration.

**Required criteria** — RFC-DRAFT-0007-AC02.

**Verify** — Use the [installation checks](../ROLLOUT.md#installation-checks) with absent extras, an unsupported reader and a custom user setting. Confirm no silent fallback or leaked fixture data.

**Back out** — Remove preset-owned links only. Verify independent tools, authored config, source files, claims and review history remain intact.
