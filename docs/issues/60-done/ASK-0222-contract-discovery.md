---
schema: "implement-rfc.card.v1"
id: "ASK-0222"
title: "Find standing contracts without loading whole guides into task context"
status: "Done"
rfcs: []
depends_on: []
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"9f982e3344be9bec71f2ef986a935e40f6117621","evidence":{"kind":"command","detail":"python3 -B -m unittest discover -s skills/agent-docs/tests passed all 29 tests. Covered registered hits past the shortlist, stronger terms and headings, excluded proposals and independent working and pinned reads."}},{"criterion":"AC02","outcome":"pass","revision":"9f982e3344be9bec71f2ef986a935e40f6117621","evidence":{"kind":"observation","detail":"Seven of eight long guides exceeded the default budget on owner test paths. All eight were browsable with context disabled and left context unchanged. Fenced lambda examples and a directory link passed. Tested missing links, anchors and symlink rejection."}},{"criterion":"AC03","outcome":"pass","revision":"9f982e3344be9bec71f2ef986a935e40f6117621","evidence":{"kind":"observation","detail":"Upgraded a disposable consumer from the preceding release through a bundle. Verified health, script bytes and unchanged sibling locks. The initial discovery candidate and release each saw four author tasks and a fresh continuation. One open comparison survived without its guide path. No consistent gain in decisions was shown. Replayed empty searches after clarifying keyword use and ranking. Project rules and inventories stayed local."}}]
---

# Find standing contracts without loading whole guides into task context

An author with no path can miss a relevant contract in a large checkout.
Long guides can exhaust a known path's context. Code examples can resemble
links and ordinary links can point to a directory.

## Acceptance

- AC01. Surface current contract matches in bounded discovery. Keep unreviewed
  proposals separate and keep working and pinned lookups independent.
- AC02. Let a project register a contract for browsing without injecting it.
  Check anchors and real links, including directories, without reading through
  symlinks or interpreting code examples as links.
- AC03. Verify a managed consumer and an ordinary design handoff. Keep project
  policies and build inventories outside the skill.
