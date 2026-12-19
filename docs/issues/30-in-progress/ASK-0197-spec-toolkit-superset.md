---
schema: "implement-rfc.card.v1"
id: "ASK-0197"
title: "Keep every RFC skill when switching to the specification toolkit"
status: "In Progress"
rfcs: []
depends_on: []
metadata: {"origin":"ASK-0190","criterion_coverage":["AC01","AC02"]}
---

# Keep every RFC skill when switching to the specification toolkit

The original preset omitted both grilling skills and remote-station. Make
the toolkit a strict superset while retaining the individual RFC bundle.

## Acceptance

- AC01. Check every RFC binding is present unchanged alongside the six
  specification additions. Document upgrade and removal for existing users.
- AC02. In a disposable MASK project, install the toolkit alongside the RFC
  bundle and remove the RFC contribution. Verify all skills remain available,
  project settings and work survive, and no station starts.
