---
schema: "implement-rfc.card.v1"
id: "ASK-0219"
title: "Show the shadow board's status on a tailnet page"
status: "Done"
rfcs: []
depends_on: []
metadata: {"filing_id":"ef478eb5-60b7-41b3-ac5b-b73c3bc0e028","origin":"Owner request, 2026-12-27","draft_sha256":"688d29e84f23474e1fef4757ec4803d54d9e57c5e72ebd20198f9b891ee09de1"}
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"b789568d02f4c7d8786585b95306379ba56484cc","evidence":{"kind":"observation","detail":"The live page shows every measured part of the gate, open items, cards in progress with their machine, and recent operations. A test compares its numbers with the service's own totals and open items over one agreement, duplicate, wrong refusal, late answer and failed command."}},{"criterion":"AC02","outcome":"pass","revision":"b789568d02f4c7d8786585b95306379ba56484cc","evidence":{"kind":"observation","detail":"Name absent from two public DNS resolvers; ports 8080 and 8081 closed on the host and the node; Funnel off; no published port. Writes are refused with 501 and leave the log unchanged. The service answered every request during deployment, and its container and node kept their start times from before the window."}},{"criterion":"AC03","outcome":"pass","revision":"b789568d02f4c7d8786585b95306379ba56484cc","evidence":{"kind":"observation","detail":"A test stops the service: the page says it is not answering, keeps every earlier number, and recovers when the service returns. The outage view was also checked by eye."}}]
---

# Show the shadow board's status on a tailnet page

The owner wants to see how the shadow window is going without running a command.

## Scope

A read-only page beside the board service, served by the same Tailscale node. The service,
its client and its answers stay exactly as they are, so the window does not restart.

## Acceptance

- AC01. The page shows progress against each measured part of the gate in RFC-ASK-0036,
  what needs a decision, who is working on what, and recent operations. Its numbers match
  the service's own report.
- AC02. It is reachable only from the tailnet, publishes no port, and cannot change
  anything. The board service keeps running while it is deployed.
- AC03. If the service stops answering, the page says so and keeps the last known state.
