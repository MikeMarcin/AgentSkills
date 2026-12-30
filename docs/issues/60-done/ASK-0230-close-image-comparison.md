---
schema: "implement-rfc.card.v1"
id: "ASK-0230"
title: "Close the picture comparison RFC"
status: "Done"
rfcs: ["RFC-ASK-0037"]
depends_on: ["ASK-0229"]
closeout_for: ["RFC-ASK-0037"]
external_depends_on: ["AttendedReviewHub:ARH-0016"]
acceptance: [{"criterion":"RFC-ASK-0037-AC01","outcome":"pass","revision":"45a292f0a94a8e0c1d6ff8e09c284752a8423a09","evidence":{"kind":"observation","detail":"CLI tests admitted two and six pictures, bound a changed picture to a new fingerprint and refused one, eight, mismatched and remote pictures with no session created. A plain version 3 session stays at state 3. The helper at 27f8bbd refuses to read, export or prepare a session holding a comparison."}},{"criterion":"RFC-ASK-0037-AC02","outcome":"pass","revision":"45a292f0a94a8e0c1d6ff8e09c284752a8423a09","evidence":{"kind":"observation","detail":"Headless Chrome drove the served page and the offline file: both opened on Wipe with the first two pictures, and the line, Flip, Diff, picture choice, zoom, pan, Next difference and filled window each changed what was shown. Accepting refreshed the session without changing the view. Emulated touch dragged the line and scrolled past it at 390 pixels. No physical phone was used."}},{"criterion":"RFC-ASK-0037-AC03","outcome":"pass","revision":"45a292f0a94a8e0c1d6ff8e09c284752a8423a09","evidence":{"kind":"observation","detail":"The page's counts equalled a separate count in the test for a known pair. One changed pixel stayed the only coloured pixel in a fitted 3840 by 2160 Diff, and a picture compared with itself reported identical."}},{"criterion":"RFC-ASK-0037-AC04","outcome":"pass","revision":"45a292f0a94a8e0c1d6ff8e09c284752a8423a09","evidence":{"kind":"observation","detail":"In Chrome the patches named one pixel in every picture and moved between 17, 33 and 9 pixels across while the main view's pixels were unchanged."}},{"criterion":"RFC-ASK-0037-AC05","outcome":"pass","revision":"45a292f0a94a8e0c1d6ff8e09c284752a8423a09","evidence":{"kind":"observation","detail":"Against the hub at AttendedReviewHub 1125d86, the native helper published a comparison, Chrome drove the same tour there and the accepted verdict returned to the origin archive. With the support header absent, publication stopped with no package table. A plain package never asked and carried no comparison field."}},{"criterion":"RFC-ASK-0037-AC06","outcome":"pass","revision":"45a292f0a94a8e0c1d6ff8e09c284752a8423a09","evidence":{"kind":"observation","detail":"The hub's parity test passed on identical bytes and failed when one byte was added to its copy. The deployed collaboration page served the same bytes as this skill."}}]
---

# Close the picture comparison RFC

Close out [RFC-ASK-0037](../../rfcs/RFC-ASK-0037-image-comparison.md).

RFC_BASE_SHA: 027dda9f98adeed8cd000338d6625fa1d15fcc0d

Planned local cards: ASK-0229 (implementation), ASK-0230 (closeout).

Execution: `direct` strategy in the design conversation's own session, chosen because it
already held the owner's decisions and trial. No independent review is required.

| Criterion | Check | Outcome | Implementation commit |
|---|---|---|---|
| RFC-ASK-0037-AC01 | Manifest, check and session tests | pass | 45a292f0a94a8e0c1d6ff8e09c284752a8423a09 |
| RFC-ASK-0037-AC02 | Served and offline pages in Chrome | pass | 45a292f0a94a8e0c1d6ff8e09c284752a8423a09 |
| RFC-ASK-0037-AC03 | Independent counts and a one-pixel 4K change | pass | 45a292f0a94a8e0c1d6ff8e09c284752a8423a09 |
| RFC-ASK-0037-AC04 | Same-spot zoom in Chrome | pass | 45a292f0a94a8e0c1d6ff8e09c284752a8423a09 |
| RFC-ASK-0037-AC05 | Publication to new and old local hubs | pass | 45a292f0a94a8e0c1d6ff8e09c284752a8423a09 |
| RFC-ASK-0037-AC06 | Hub parity check with a changed byte | pass | 45a292f0a94a8e0c1d6ff8e09c284752a8423a09 |

AttendedReviewHub finished ARH-0016 at `cdfdf22fdb2e000b5a8613226d637f97168d9f71`. Its implementation is `1125d86`.

## Verification

- The attended-review suite passed 93 tests with Chrome and the companion hub, and
  the hub suite passed 126 with this skill's checkout.
- The other suites in `scripts/run_tests.py` passed, run in two parts because of a time
  limit. `test_interruption_leaves_nothing_behind` in secret-scan failed once on a busy
  machine and passed three times alone. This work does not touch that skill.
- An early check found that an earlier helper could still read a comparison session's
  SQLite state and export it without pictures. The database version now stops it.
- Closeout is the primary's own review. No independent review ran.

Touch was emulated in Chrome. No physical phone, real Blender render or 4K hosted
capture was tried. Fleet delivery is an operation outside these criteria.
