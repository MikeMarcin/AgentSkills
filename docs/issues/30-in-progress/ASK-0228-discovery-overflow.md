---
schema: "implement-rfc.card.v1"
id: "ASK-0228"
title: "Preserve strong AgentDocs leads when alternatives overflow"
status: "In Progress"
rfcs: []
depends_on: []
---

# Preserve strong AgentDocs leads when alternatives overflow

Implement the approved discovery contract against
`2c5163ce95bb4655efff885fa337df59182c3e7a`. Keep overlapping matches and
coverage across literal alternatives when the existing candidate limit applies.
Preserve candidate authority, source revision, scope exclusions, ranking,
diversity and output bounds. Context, specs and validation keep their existing
behavior.

## Acceptance

- AC01. Through the linked public CLI, a uniquely strongest deeper guide wins
  over two sets of 100 shallow hits, including with a third literal that misses.
  A sole deeper heading hit survives an unrelated generic flood, and changing
  the alternative changes the lead. Verify true misses and deterministic order.
- AC02. Keep scoring within 96 candidates and excerpts within 180 characters,
  with at most five results. Verify the normal search path, the five-term
  overflow path, working versus pinned sources and registration, excluded
  sources, no-registry lookup and read-only behavior.
- AC03. Verify the named AITO and BetterPullReview leads at their pinned source
  revisions through disposable consumers. Check scoped Striker context and
  provide a tested patch for the AITO consumer's managed regression.
- AC04. Record baseline and candidate search invocations, full reads and bytes,
  CPU and output size on fixtures and both consumers. Update the standing skill
  contract and matching eval, then run the focused suite and repository gate.
