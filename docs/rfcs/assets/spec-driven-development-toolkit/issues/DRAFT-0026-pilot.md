---
schema: "implement-rfc.card.v1"
id: "DRAFT-0026"
title: "Demonstrate a two-worker handoff without chat"
status: "Backlog"
rfcs: ["RFC-DRAFT-0007"]
depends_on: ["DRAFT-0001","DRAFT-0005","DRAFT-0006","DRAFT-0007","DRAFT-0010","DRAFT-0011"]
metadata: {"criterion_coverage":["RFC-DRAFT-0007-AC01"]}
---

# Demonstrate a two-worker handoff without chat

[Qualify the toolkit in stages and preserve a way back](../rfcs/RFC-DRAFT-0007-adoption.md#acceptance) · [two-workers](../MILESTONES.md#two-workers) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own the first cross-tool acceptance run, including the two real session identities, human action and fresh reader. Avoid bringing in the preset, history service or UI.

**Required criteria** — RFC-DRAFT-0007-AC01.

**Verify** — Follow the [pilot script](../PILOT.md#two-worktrees). Capture the actual operation and evidence references in order. Preserve failed or pending steps and compare the main ref and status before and after.

**Back out** — Stop the isolated endpoint after exporting the fixture receipts. Keep local edits and pending decisions. Leave any real tracker untouched.
