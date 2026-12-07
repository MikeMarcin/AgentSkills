---
schema: "implement-rfc.card.v1"
id: "DRAFT-0009"
title: "Fail-closed cold-archive (NAS) offload and archive index"
status: "Backlog"
rfcs: ["RFC-DRAFT-0002"]
depends_on: ["DRAFT-0004"]
---

# Fail-closed cold-archive (NAS) offload and archive index

## Scope and acceptance

Implement [RFC-DRAFT-0002](../rfcs/RFC-DRAFT-0002-disk-hygiene-pruning-declutter-and-watch.md)
AC09–AC10 in `skills/disk-hygiene/`:

- Optional `cold_archive` destination adapter in personal config supporting
  mounted-share paths (with mountpoint/reachability + headroom guard) and/or
  `rsync`-over-SSH/tailnet targets (reusing existing OS/SSH auth, no credentials
  stored).
- `archive-and-remove` action in `plan` / `apply`: copy → checksum/manifest
  verify → delete local copy only after verification passes; fail closed leaving
  local files untouched on any mount, reachability, space or checksum error.
- Optional `--strip-builds` exclusion of regenerable build/dependency directories
  recorded in `manifest.json`, plus offload support for salvage bundles.
- Local `~/.local/state/disk-hygiene/archive-index.jsonl` ledger and
  `archived --search --json` subcommand, plus fixture tests.
