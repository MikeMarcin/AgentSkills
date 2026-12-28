---
schema: "implement-rfc.card.v1"
id: "ASK-0223"
title: "Judge motion that game code generates at run time"
status: "In Progress"
rfcs: []
depends_on: []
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
