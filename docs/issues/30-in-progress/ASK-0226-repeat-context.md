---
schema: "implement-rfc.card.v1"
id: "ASK-0226"
title: "Skip unchanged guidance on repeat Agent Docs lookups"
status: "In Progress"
rfcs: []
depends_on: []
---

# Skip unchanged guidance on repeat Agent Docs lookups

A caller changing tasks needs the newly applicable instructions. Returning
thousands of characters of unchanged parent guidance again wastes context.
The reader still needs to check the full set of rules and evidence.

## Acceptance

- AC01. Give the agent a cheap, explicit way to reuse guidance already in
  the conversation. Keep a source reference for omitted text. Show changed
  or newly applicable sections even across scopes, tasks and revisions.
  A first lookup and existing callers still work without setup.
- AC02. Check the full applicable chain for constraints and stale evidence.
  Preserve errors and unresolved status. Missing evidence of prior reading
  cannot suppress text. Keep the output bounded.
- AC03. Document when to reuse and how to recover. Verify the CLI in two
  disposable consumer projects, include negative controls, and measure
  actual repeat output. Defer model trials.
