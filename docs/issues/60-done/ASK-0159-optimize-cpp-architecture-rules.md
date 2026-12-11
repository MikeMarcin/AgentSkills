---
schema: implement-rfc.card.v1
id: ASK-0159
title: Optimize cpp-architecture-rules
status: "Done"
rfcs: []
depends_on: []
metadata: {"baseline":"1bcc30c84c25e018160120d09d08c4d63c9e0eac","reservation":"docs/issues/_reservations/ASK-0159--ASK-0159--a74671676386.json","mandate_revision":2}
acceptance: [{"criterion":"AC1","outcome":"pass","revision":"349281dc7b25db254d5d770bdfea1999f7d4b6e7","evidence":{"kind":"command","detail":"Identical captured consumer workload on Python 3.15.0: 2,274 paths, 60 scope calls, 17 distinct scope/exclusion requests. After two warmup pairs, nine alternating replays matched all ordered results (SHA-256 998ee193150802fafb0d0a7c23616a6f35aa415427c135ac02acc2dbc5119edd). Scope median 568.338 to 36.274 ms, a 15.67x gain. Ranges 522.300–652.705 and 32.518–68.226 ms."}},{"criterion":"AC2","outcome":"pass","revision":"349281dc7b25db254d5d770bdfea1999f7d4b6e7","evidence":{"kind":"command","detail":"Engine unittest suite passed all 37 tests under Python 3.15.0. Both POSIX path regressions also passed on Python 3.13.7. Cases include recursive and hidden paths, underlying tree spelling, normalization, case, exclusions and exact named lookup. Documentation structure and package privacy had zero findings."}},{"criterion":"AC3","outcome":"pass","revision":"349281dc7b25db254d5d770bdfea1999f7d4b6e7","evidence":{"kind":"command","detail":"The public architecture wrapper with the original and candidate MASK package checked identical consumer source (95de9839dcde2da00a3deef78373c23909acbc71) with Python 3.15.0. Candidate payload sha256:d9a4ec48fd0ebd62a2efb77b56fad89c24df09fd9783f0b01703b808d1ae96d1. All six timed launches exited 0 with identical output. Both missing-root controls exited 2 with the same diagnostic. Both --no-prefilter runs also exited 0 with identical stdout and stderr. Full-check timings ranged from 8.06 to 11.05 s with the original package and 8.93 to 11.24 s with the candidate, with medians of 8.15 s and 9.98 s. The wall-clock comparison did not show an end-to-end speedup from the shared scope change alone."}}]
---

# Optimize cpp-architecture-rules

Standalone follow-up to [ASK-0151](ASK-0151-cpp-architecture-rules-engine.md).
The owner clarified that the performance of the consuming architecture check
is the goal. The canonical skill change covers scope matching, a measured
hotspot in that check.

- AC1 measures scope matching against the consuming rule table and source tree
  under the same interpreter before and after the change.
- AC2 preserves POSIX scope and exclusion semantics, exact paths, and sorted
  results. Run the existing engine suite and focused path edge cases.
- AC3 exercises the consuming architecture check using the exact candidate
  package and compares diagnostic order, outcome and timing with the baseline.
