---
schema: "implement-rfc.card.v1"
id: "ASK-0209"
title: "Prove secret-scan read every byte"
status: "In Progress"
rfcs: []
depends_on: []
---

# Prove secret-scan read every byte

## Scope

Athens checks a release folder with its own BetterLeaks wrapper. That wrapper
confirms that the scanner read every byte, which `secret-scan` does not. Add what
Athens needs, so it can use the skill. Moving Athens is separate work.

## Acceptance

- AC1: A staged, tracked or folder scan compares the bytes the scanner reports
  with the bytes it was given, and exits 2 when some were not read. Every scan
  exits 2 when the scanner does not report that it finished.
- AC2: A finding that spans lines also gives its last line.
- AC3: A project's own detector can have a filter. A default detector cannot.
- AC4: The new check raises no false alarm on this repository or on two others
  that hold images and archives.
