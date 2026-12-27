---
schema: "implement-rfc.card.v1"
id: "ASK-0216"
title: "Run the service on the NAS and race real machines"
status: "In Progress"
rfcs: ["RFC-ASK-0036"]
depends_on: ["ASK-0214", "ASK-0215"]
metadata: {"covers":["RFC-ASK-0036-AC04", "RFC-ASK-0036-AC06", "RFC-ASK-0036-AC07"]}
---

# Run the service on the NAS and race real machines

[RFC-ASK-0036](../../rfcs/RFC-ASK-0036-shadow-board-service.md#acceptance)

## Scope

Own the container, Tailscale node, machine enrollment and the synthetic race project. Every key, node and access rule is an owner step. The NAS receives no repository keys.

## Criteria

RFC-ASK-0036-AC04, RFC-ASK-0036-AC06, RFC-ASK-0036-AC07. A criterion shared with another card stays open until both parts pass.

## Verify

Run the race tests from three real machines including Windows. Probe from outside the tailnet. Rebuild without the NAS.
