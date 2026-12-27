---
schema: "implement-rfc.card.v1"
id: "ASK-0213"
title: "Serve one fleet-wide board state to several machines"
status: "Done"
rfcs: ["RFC-ASK-0036"]
depends_on: []
metadata: {"covers":["RFC-ASK-0036-AC03", "RFC-ASK-0036-AC04", "RFC-ASK-0036-AC06"]}
acceptance: [{"criterion":"RFC-ASK-0036-AC03","outcome":"pass","revision":"d9209b734d238b1fe6299ef38adf976235eb8aae","evidence":{"kind":"observation","detail":"test_recorded_history_of_duplicate_ids replayed the 12 duplicated IDs from two clients. The service never offered a used ID and every reuse was recorded as a conflict. A separate replay of all 1,327 reservation receipts from three projects also caught every reuse; 5 receipts were unseen because Git used numbers with no receipt."}},{"criterion":"RFC-ASK-0036-AC04 local part","outcome":"pass","revision":"d9209b734d238b1fe6299ef38adf976235eb8aae","evidence":{"kind":"observation","detail":"Twelve client processes under three machine identities on one Mac raced each claim and reservation: one winner and no shared ID. A service killed after deciding replayed the original grant. Three real machines including Windows remain for ASK-0216."}},{"criterion":"RFC-ASK-0036-AC06 local part","outcome":"pass","revision":"d9209b734d238b1fe6299ef38adf976235eb8aae","evidence":{"kind":"observation","detail":"Another project, a missing project and a revoked token were refused, tokens were absent from storage, and titles or free text were rejected. Tailnet reachability remains for ASK-0216."}}]
---

# Serve one fleet-wide board state to several machines

[RFC-ASK-0036](../../rfcs/RFC-ASK-0036-shadow-board-service.md#acceptance)

## Scope

Own the service, its SQLite storage, per-machine tokens and the client library in `services/board/` and `skills/implement-rfc/scripts/`. Add the narrow `AGENTS.md` exception. No board command calls the client yet. No deployment, real project or real token.

## Criteria

RFC-ASK-0036-AC03, RFC-ASK-0036-AC04, RFC-ASK-0036-AC06. A criterion shared with another card stays open until both parts pass.

## Verify

Run the service and clients as separate processes. Race claims and reservations. Kill the service between a decision and its reply, then retry. Replay the 12 recorded duplicate reservations. Try a revoked token, another project, a slow server and a redirecting server.
