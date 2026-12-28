---
schema: "implement-rfc.card.v1"
id: "ASK-0221"
title: "Find candidate owners before a design picks a local implementation"
status: "Done"
rfcs: []
depends_on: []
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"c2d0971e9b8d0844659146604c60a7c554d2223f","evidence":{"kind":"observation","detail":"In unregistered multi-project sources the discover CLI found a payments owner via idempotency with zero matches for double charge. A second consumer found projection and receiver documentation for wear with technical alternatives. The five-excerpt limit and diversification tests passed."}},{"criterion":"AC02","outcome":"pass","revision":"c2d0971e9b8d0844659146604c60a7c554d2223f","evidence":{"kind":"command","detail":"python -B -m unittest discover -s skills/agent-docs/tests -v passed all 24 tests including isolated working and pinned searches, retired documentation, missing registries and unchanged contract and context behavior."}},{"criterion":"AC03","outcome":"pass","revision":"c2d0971e9b8d0844659146604c60a7c554d2223f","evidence":{"kind":"observation","detail":"Two fixture roots using one linked entry point saw only their own excerpts. Exercised a plain snapshot and a historical Git revision. scripts/skill_evals.py check, scripts/verify_documentation.py and validate_portable_agents.py --source-only passed. Routing examples are checked offline, not a claim about live host invocation."}}]
---

# Find candidate owners before a design picks a local implementation

A repository may already have guidance across many libraries with no registered
standing specs. An author starting from a user need should be able to find
candidate mechanisms even without knowing the affected path. A literal search
for the user's phrase alone can miss the terminology in the code.

Keep standing contract lookup and task context separate from candidate discovery.
Show how to check one candidate against a real consumer and carry forward a gap.

## Acceptance

- AC01. Find a relevant source in an unregistered multi-project checkout with
  a short query that includes alternative terminology. Keep the output bounded.
- AC02. Keep discovery read-only and scoped to the selected checkout or revision.
  Do not present inferred candidates as current contracts or change existing
  contract and context results.
- AC03. Exercise the portable skill from two different consumers, including a
  linked installation, and check the trigger and decision examples.
