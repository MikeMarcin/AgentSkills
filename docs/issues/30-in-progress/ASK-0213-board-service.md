---
schema: "implement-rfc.card.v1"
id: "ASK-0213"
title: "Serve one fleet-wide board state to several machines"
status: "In Progress"
rfcs: ["RFC-ASK-0036"]
depends_on: []
metadata: {"covers":["RFC-ASK-0036-AC03", "RFC-ASK-0036-AC04", "RFC-ASK-0036-AC06"]}
---

# Serve one fleet-wide board state to several machines

[RFC-ASK-0036](../../rfcs/RFC-ASK-0036-shadow-board-service.md#acceptance)

## Scope

Own the service, its SQLite storage, per-machine tokens and the client library in `services/board/` and `skills/implement-rfc/scripts/`. Add the narrow `AGENTS.md` exception. No board command calls the client yet. No deployment, real project or real token.

## Criteria

RFC-ASK-0036-AC03, RFC-ASK-0036-AC04, RFC-ASK-0036-AC06. A criterion shared with another card stays open until both parts pass.

## Verify

Run the service and clients as separate processes. Race claims and reservations. Kill the service between a decision and its reply, then retry. Replay the 12 recorded duplicate reservations. Try a revoked token, another project, a slow server and a redirecting server.
