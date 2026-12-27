---
schema: "implement-rfc.card.v1"
id: "ASK-0216"
title: "Run the service on the NAS and race real machines"
status: "Done"
rfcs: ["RFC-ASK-0036"]
depends_on: ["ASK-0214", "ASK-0215"]
metadata: {"covers":["RFC-ASK-0036-AC04", "RFC-ASK-0036-AC06", "RFC-ASK-0036-AC07"]}
acceptance: [{"criterion":"RFC-ASK-0036-AC04","outcome":"pass","revision":"74e3f4b94fedb79344e434a5753050d8606823bf","evidence":{"kind":"observation","detail":"The race ran against the service on the NAS from two Macs and native Windows Python, over Tailscale. 60 claim rounds with six sessions each had one winner every round (19, 19 and 22 by machine). 12 lost-reply rounds, 8 kills under load covering 24 rounds, 3 stale owners and 3 machines that vanished produced no second winner. 360 reserved numbers had no repeat. The real claim command ran in all three clones at once for 6 rounds and the service caught all 12 duplicates. All questions were in flight together in 113 of 116 rounds. A first run failed 3 of 10 steps because the race could not read the helper's replies; the second, complete run passed all 10."}},{"criterion":"RFC-ASK-0036-AC06","outcome":"pass","revision":"74e3f4b94fedb79344e434a5753050d8606823bf","evidence":{"kind":"observation","detail":"On the deployed service an unknown token got 401, a token for another project 404 and a revoked token 401. The service has no public DNS address, its containers publish no port, Funnel is off, and the NAS's home-network address does not serve it on 8080 or 443. The probe came from a machine on the home network using the non-tailnet address; no device on an outside network was used. Unit tests confirm titles and text are refused and never stored."}},{"criterion":"RFC-ASK-0036-AC07","outcome":"pass","revision":"74e3f4b94fedb79344e434a5753050d8606823bf","evidence":{"kind":"observation","detail":"The second Mac rebuilt the service twice with its own empty database, using nothing from the NAS database or backups: from board-state and receipts, then with board-state deleted from the checkpoint on main and receipts. Both had all 529 acknowledged operations, 0 missing, no repeated numbers, the earlier claim ended, and all 120 cards matching Git. The NAS service stayed up during this. Separately, the NAS service went back to an older backup, refused questions until the machines caught it up, and had 0 gaps."}}]
---

# Run the service on the NAS and race real machines

[RFC-ASK-0036](../../rfcs/RFC-ASK-0036-shadow-board-service.md#acceptance)

## Scope

Own the container, Tailscale node, machine enrollment and the synthetic race project. Every key, node and access rule is an owner step. The NAS receives no repository keys.

## Criteria

RFC-ASK-0036-AC04, RFC-ASK-0036-AC06, RFC-ASK-0036-AC07. A criterion shared with another card stays open until both parts pass.

## Verify

Run the race tests from three real machines including Windows. Probe from outside the tailnet. Rebuild without the NAS.
