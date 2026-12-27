---
schema: "implement-rfc.card.v1"
id: "ASK-0214"
title: "Keep the board recoverable from Git alone"
status: "Done"
rfcs: ["RFC-ASK-0036"]
depends_on: ["ASK-0213"]
metadata: {"covers":["RFC-ASK-0036-AC07", "RFC-ASK-0036-AC08", "RFC-ASK-0036-AC09"]}
acceptance: [{"criterion":"RFC-ASK-0036-AC07 local part","outcome":"pass","revision":"df13956b59d61c1dbff3caa6ae69da46be4980f5","evidence":{"kind":"observation","detail":"Two tests delete the database and rebuild on a clone that never saw the project, once from board-state and once from the main checkpoint with board-state deleted, each with client receipts. Every acknowledged operation was present or covered by the checkpoint, statuses matched Git, new IDs started above every offered one, and a finish under an old claim was refused as old-epoch. The deployed service remains for ASK-0216."}},{"criterion":"RFC-ASK-0036-AC08","outcome":"pass","revision":"df13956b59d61c1dbff3caa6ae69da46be4980f5","evidence":{"kind":"observation","detail":"With the service stopped, status listed every card and its age, also with the remote gone. Export produced a branch that issue_board validate and claim accepted, with working links. Local copies of the AgentSkills (218 cards) and BetterPullReview (2,697 cards) boards exported with no card changed."}},{"criterion":"RFC-ASK-0036-AC09","outcome":"pass","revision":"df13956b59d61c1dbff3caa6ae69da46be4980f5","evidence":{"kind":"observation","detail":"Separate processes on one Mac against a local bare remote that permits forced pushes. Three clients saving the same operations made one commit per operation. Another client saved what a stopped one left. A landing and its checkpoint went out in one push. Checkpoints lost the race twice each time and still landed with no lost commit. Missing cards and landings were refused. board-state holds no workflow files and shares no history with main. All 19 deliberate breaks were caught."}}]
---

# Keep the board recoverable from Git alone

[RFC-ASK-0036](../../rfcs/RFC-ASK-0036-shadow-board-service.md#acceptance)

## Scope

Own the client-side `board-state` writer, checkpoints on `main`, both rebuild paths, opaque aliases for public repositories and export to ordinary board folders. Use disposable repositories and local bare remotes.

## Criteria

RFC-ASK-0036-AC07, RFC-ASK-0036-AC08, RFC-ASK-0036-AC09. A criterion shared with another card stays open until both parts pass.

## Verify

Push the same operations from two machines at once. Stop a machine before it pushes and act from another. Delete the database and rebuild from each source. Move `main` during a checkpoint. Cite a missing landing. Inspect pushed bytes for machine names, titles and card text.
