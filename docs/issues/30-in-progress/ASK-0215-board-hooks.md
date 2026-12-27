---
schema: "implement-rfc.card.v1"
id: "ASK-0215"
title: "Compare every board command with the service"
status: "In Progress"
rfcs: ["RFC-ASK-0036"]
depends_on: ["ASK-0213"]
metadata: {"covers":["RFC-ASK-0036-AC01", "RFC-ASK-0036-AC02", "RFC-ASK-0036-AC05"]}
---

# Compare every board command with the service

[RFC-ASK-0036](../../rfcs/RFC-ASK-0036-shadow-board-service.md#acceptance)

## Scope

Own the per-project setting, the ask and report calls in the board commands, the private queue, the reconciler and the report. Unenrolled projects stay byte-for-byte unchanged.

## Criteria

RFC-ASK-0036-AC01, RFC-ASK-0036-AC02, RFC-ASK-0036-AC05. A criterion shared with another card stays open until both parts pass.

## Verify

Run every board command with the service healthy, stopped, slow and returning garbage, and compare exit codes, output and Git trees. Bypass the hooks. Inject a wrong answer.
