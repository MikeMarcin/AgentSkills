---
schema: "implement-rfc.card.v1"
id: "ASK-0226"
title: "Skip unchanged guidance on repeat Agent Docs lookups"
status: "Done"
rfcs: []
depends_on: []
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"1e759ef2fe2a0f897a500fbf9d70d98270c2d830","evidence":{"kind":"observation","detail":"The opt-in receipt returns grouped source, revision, digest, role and section line references for unchanged text. New tasks, paths and roles and a changed digest replay text. The two symlinked consumer controls returned byte-identical first and no-receipt outputs against the baseline."}},{"criterion":"AC02","outcome":"pass","revision":"1e759ef2fe2a0f897a500fbf9d70d98270c2d830","evidence":{"kind":"observation","detail":"CLI tests preserved exit 2 for reused sources with broken links, lost or changed anchors and conflicts in sections after budget exhaustion. Budget-limited text was not recorded. Missing, foreign, oversized, partial or invalid receipts did not suppress text, and existing receipt files and consumer paths could not be overwritten."}},{"criterion":"AC03","outcome":"pass","revision":"1e759ef2fe2a0f897a500fbf9d70d98270c2d830","evidence":{"kind":"observation","detail":"Documented same-conversation reuse, fallback and continuation. Exact-candidate repeat JSON was 3737 to 531 bytes in the short-heading fixture and 9127 to 943 bytes with a registered contract. Four budget-limited calls emitted all 16 sections once and exited 2, 2, 2, 0. All 32 Agent Docs tests, the eval catalog and 14 scorer tests passed. Model trials were deferred."}}]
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
