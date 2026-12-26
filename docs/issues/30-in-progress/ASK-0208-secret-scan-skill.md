---
schema: "implement-rfc.card.v1"
id: "ASK-0208"
title: "Share one secret scanner as a skill"
status: "In Progress"
rfcs: []
depends_on: []
---

# Share one secret scanner as a skill

## Scope

Add `skills/secret-scan/`: one pinned BetterLeaks wrapper to replace the separate
copies that projects maintain. Consumers call the installed script directly.
Their detectors and exceptions stay in `.mask/skill-config/secret-scan/config.toml`.
Use it on this repository first. Moving other projects is separate work.

## Acceptance

- AC1: Staged, tracked, history and folder scans find a synthetic secret, and
  never print it. History includes deleted archives and files holding zero bytes.
- AC2: Skipped input, a missing or changed scanner, a rejected project config and
  an unavailable macOS network block all exit 2, never 0.
- AC3: On macOS the scanner runs without network access.
- AC4: A secret in a file name is hidden from output. Its folder, rule and commit
  remain.
- AC5: Project config can add detectors and exact file-and-value exceptions. It
  cannot replace the defaults or exempt a whole file or rule.
- AC6: This repository's tracked files and history are scanned, and its
  pre-commit hook blocks a synthetic secret.
