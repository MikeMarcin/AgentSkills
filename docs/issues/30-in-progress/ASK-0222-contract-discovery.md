---
schema: "implement-rfc.card.v1"
id: "ASK-0222"
title: "Find standing contracts without loading whole guides into task context"
status: "In Progress"
rfcs: []
depends_on: []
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
