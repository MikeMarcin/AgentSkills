---
schema: "implement-rfc.card.v1"
id: "ASK-0214"
title: "Keep the board recoverable from Git alone"
status: "In Progress"
rfcs: ["RFC-ASK-0036"]
depends_on: ["ASK-0213"]
metadata: {"covers":["RFC-ASK-0036-AC07", "RFC-ASK-0036-AC08", "RFC-ASK-0036-AC09"]}
---

# Keep the board recoverable from Git alone

[RFC-ASK-0036](../../rfcs/RFC-ASK-0036-shadow-board-service.md#acceptance)

## Scope

Own the client-side `board-state` writer, checkpoints on `main`, both rebuild paths, opaque aliases for public repositories and export to ordinary board folders. Use disposable repositories and local bare remotes.

## Criteria

RFC-ASK-0036-AC07, RFC-ASK-0036-AC08, RFC-ASK-0036-AC09. A criterion shared with another card stays open until both parts pass.

## Verify

Push the same operations from two machines at once. Stop a machine before it pushes and act from another. Delete the database and rebuild from each source. Move `main` during a checkpoint. Cite a missing landing. Inspect pushed bytes for machine names, titles and card text.
