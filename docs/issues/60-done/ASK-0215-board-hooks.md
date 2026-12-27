---
schema: "implement-rfc.card.v1"
id: "ASK-0215"
title: "Compare every board command with the service"
status: "Done"
rfcs: ["RFC-ASK-0036"]
depends_on: ["ASK-0213"]
metadata: {"covers":["RFC-ASK-0036-AC01", "RFC-ASK-0036-AC02", "RFC-ASK-0036-AC05"]}
acceptance: [{"criterion":"RFC-ASK-0036-AC01","outcome":"pass","revision":"7504b270b11f5e201d958bb255e6c12e9618bc08","evidence":{"kind":"observation","detail":"One script of 19 board and filing commands, both succeeding and failing, ran against a project with no settings and against an enrolled one with the service healthy, healthy and saving, stopped, slow, returning garbage, redirecting, and with unwritable local state. Exit codes, output, files, history and refs were identical apart from commit IDs, random receipt names and times. The slowest command took less than 2 seconds longer than the slowest one without the service. Run on one Mac; other systems remain for ASK-0216."}},{"criterion":"RFC-ASK-0036-AC02","outcome":"pass","revision":"7504b270b11f5e201d958bb255e6c12e9618bc08","evidence":{"kind":"observation","detail":"With another project enrolled on the same machine, the script sent no request and left the settings folder and private refs unchanged. With no settings, no folder was created."}},{"criterion":"RFC-ASK-0036-AC05","outcome":"pass","revision":"7504b270b11f5e201d958bb255e6c12e9618bc08","evidence":{"kind":"observation","detail":"Hand-made status moves, a hand-taken number and a move made through a merge were reported as unseen. Deliberately wrong answers were reported as a wrong refusal and wrong grants. Scratch copies of AgentSkills and BetterPullReview reconciled from 30 days ago reported all 290 and 1,215 changes and matched main exactly. All 21 deliberate breaks were caught."}}]
---

# Compare every board command with the service

[RFC-ASK-0036](../../rfcs/RFC-ASK-0036-shadow-board-service.md#acceptance)

## Scope

Own the per-project setting, the ask and report calls in the board commands, the private queue, the reconciler and the report. Unenrolled projects stay byte-for-byte unchanged.

## Criteria

RFC-ASK-0036-AC01, RFC-ASK-0036-AC02, RFC-ASK-0036-AC05. A criterion shared with another card stays open until both parts pass.

## Verify

Run every board command with the service healthy, stopped, slow and returning garbage, and compare exit codes, output and Git trees. Bypass the hooks. Inject a wrong answer.
