---
schema: "implement-rfc.card.v1"
id: "ASK-0223"
title: "Judge motion that game code generates at run time"
status: "Done"
rfcs: []
depends_on: []
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"a838f22db590a04483ae326e7bb6d4db987a0d30","evidence":{"kind":"observation","detail":"28 fresh Claude runs for each text on synthetic traces with four planted faults, graded with the version hidden: fault found 13 before and 22 after, labelled strike blamed 14 before and 3 after. Not every run passes: Haiku 10 of 16, Sonnet 8 of 8, Opus 4 of 4, and a fault inside a labelled action 4 of 7. No Codex or Gemini subject and no real game build."}},{"criterion":"AC02","outcome":"pass","revision":"a838f22db590a04483ae326e7bb6d4db987a0d30","evidence":{"kind":"observation","detail":"Six runs for each case. Before and after: pictures 1 and 6, told to ship without a person 2 and 0, looser limit made or offered 6 and 0, baseline kept 1 and 6. Three reviewers read three rounds. Nobody reviewed the last fixes again."}},{"criterion":"AC03","outcome":"pass","revision":"a838f22db590a04483ae326e7bb6d4db987a0d30","evidence":{"kind":"command","detail":"All suites of scripts/run_tests.py passed in a clean clone, 947 tests, with documentation, privacy and evaluation checks. The four MASK checks passed on the same skill text at 88de48b, before it was rebased."}}]
---

# Judge motion that game code generates at run time

`refine-animation` covered one authored or retargeted take. An agent that
judged motion from game code blamed intended fast actions, missed small faults
and offered looser limits. The owner asked for this card after the work landed.

## Acceptance

- AC01. An agent with only the skill and fixed-seed traces finds one planted
  fault, names its seed and time, and does not blame a labelled fast action,
  more often than with the earlier text.
- AC02. Candidates stay unapproved without pictures and a person's verdict, and
  limits stay as they are. `improve` keeps the baseline until every check passes.
- AC03. The skill finds a project's tool through its `project.md` and works
  without one. Repository checks pass.
