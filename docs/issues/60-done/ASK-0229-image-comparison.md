---
schema: "implement-rfc.card.v1"
id: "ASK-0229"
title: "Compare pictures of one view in attended review"
status: "Done"
rfcs: ["RFC-ASK-0037"]
depends_on: []
metadata: {"covers":["RFC-ASK-0037-AC01","RFC-ASK-0037-AC02","RFC-ASK-0037-AC03","RFC-ASK-0037-AC04","RFC-ASK-0037-AC05"]}
acceptance: [{"criterion":"RFC-ASK-0037-AC01","outcome":"pass","revision":"45a292f0a94a8e0c1d6ff8e09c284752a8423a09","evidence":{"kind":"observation","detail":"CLI tests admitted two and six pictures, bound a changed picture to a new fingerprint and refused one, eight, mismatched and remote pictures with no session created. A plain version 3 session stays at state 3. The helper at 27f8bbd refuses to read, export or prepare a session holding a comparison."}},{"criterion":"RFC-ASK-0037-AC02","outcome":"pass","revision":"45a292f0a94a8e0c1d6ff8e09c284752a8423a09","evidence":{"kind":"observation","detail":"Headless Chrome drove the served page and the offline file: both opened on Wipe with the first two pictures, and the line, Flip, Diff, picture choice, zoom, pan, Next difference and filled window each changed what was shown. Accepting refreshed the session without changing the view. Emulated touch dragged the line and scrolled past it at 390 pixels. No physical phone was used."}},{"criterion":"RFC-ASK-0037-AC03","outcome":"pass","revision":"45a292f0a94a8e0c1d6ff8e09c284752a8423a09","evidence":{"kind":"observation","detail":"The page's counts equalled a separate count in the test for a known pair. One changed pixel stayed the only coloured pixel in a fitted 3840 by 2160 Diff, and a picture compared with itself reported identical."}},{"criterion":"RFC-ASK-0037-AC04","outcome":"pass","revision":"45a292f0a94a8e0c1d6ff8e09c284752a8423a09","evidence":{"kind":"observation","detail":"In Chrome the patches named one pixel in every picture and moved between 17, 33 and 9 pixels across while the main view's pixels were unchanged."}},{"criterion":"RFC-ASK-0037-AC05","outcome":"pass","revision":"45a292f0a94a8e0c1d6ff8e09c284752a8423a09","evidence":{"kind":"observation","detail":"Against the hub at AttendedReviewHub 1125d86, the native helper published a comparison, Chrome drove the same tour there and the accepted verdict returned to the origin archive. With the support header absent, publication stopped with no package table. A plain package never asked and carried no comparison field."}}]
---

# Compare pictures of one view in attended review

[RFC-ASK-0037](../../rfcs/RFC-ASK-0037-image-comparison.md#acceptance)

## Scope

Own `skills/attended-review/**` for the manifest field, checks, state version, viewer,
offline file, hosted publisher and authoring guide. AttendedReviewHub owns its receiving
side as ARH-0016.

## Verify

Run the attended-review suite and drive the served page, the offline file and a local hub
in headless Chrome.
