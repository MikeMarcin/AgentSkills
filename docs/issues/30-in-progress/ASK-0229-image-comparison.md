---
schema: "implement-rfc.card.v1"
id: "ASK-0229"
title: "Compare pictures of one view in attended review"
status: "In Progress"
rfcs: ["RFC-ASK-0037"]
depends_on: []
metadata: {"covers":["RFC-ASK-0037-AC01","RFC-ASK-0037-AC02","RFC-ASK-0037-AC03","RFC-ASK-0037-AC04","RFC-ASK-0037-AC05"]}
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
