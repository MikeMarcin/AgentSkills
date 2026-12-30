---
schema: "implement-rfc.card.v1"
id: "ASK-0230"
title: "Close the picture comparison RFC"
status: "In Progress"
rfcs: ["RFC-ASK-0037"]
depends_on: ["ASK-0229"]
closeout_for: ["RFC-ASK-0037"]
external_depends_on: ["AttendedReviewHub:ARH-0016"]
---

# Close the picture comparison RFC

Close out [RFC-ASK-0037](../../rfcs/RFC-ASK-0037-image-comparison.md).

RFC_BASE_SHA: 027dda9f98adeed8cd000338d6625fa1d15fcc0d

Planned local cards: ASK-0229 (implementation), ASK-0230 (closeout).

Execution: `direct` strategy in the design conversation's own session, chosen because it
already held the owner's decisions and trial. No independent review is required.

| Criterion | Check | Outcome | Implementation commit |
|---|---|---|---|
| RFC-ASK-0037-AC01 | Manifest, check and session tests | Not run | |
| RFC-ASK-0037-AC02 | Served and offline pages in Chrome | Not run | |
| RFC-ASK-0037-AC03 | Independent counts and a one-pixel 4K change | Not run | |
| RFC-ASK-0037-AC04 | Same-spot zoom in Chrome | Not run | |
| RFC-ASK-0037-AC05 | Publication to new and old local hubs | Not run | |
| RFC-ASK-0037-AC06 | Hub parity check with a changed byte | Not run | |
