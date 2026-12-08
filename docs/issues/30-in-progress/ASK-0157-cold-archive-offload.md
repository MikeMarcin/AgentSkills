---
schema: "implement-rfc.card.v1"
id: "ASK-0157"
title: "Fail-closed cold-archive (NAS) offload and archive index"
status: "In Progress"
rfcs: ["RFC-ASK-0026"]
depends_on: ["ASK-0155"]
metadata: {"milestone_plan":{"id":"agentic-disk-hygiene","path":"docs/rfcs/plans/agentic-disk-hygiene/milestone-plan.json"},"imported_from":"DRAFT-0009"}
---

# Fail-closed cold-archive (NAS) offload and archive index

## Scope and acceptance

Implement [RFC-ASK-0026](../../rfcs/RFC-ASK-0026-disk-hygiene-pruning-declutter-and-watch.md)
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
