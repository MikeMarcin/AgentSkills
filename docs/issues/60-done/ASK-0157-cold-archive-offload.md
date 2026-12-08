---
schema: "implement-rfc.card.v1"
id: "ASK-0157"
title: "Fail-closed cold-archive (NAS) offload and archive index"
status: "Done"
rfcs: ["RFC-ASK-0026"]
depends_on: ["ASK-0155"]
metadata: {"milestone_plan":{"id":"agentic-disk-hygiene","path":"docs/rfcs/plans/agentic-disk-hygiene/milestone-plan.json"},"imported_from":"DRAFT-0009"}
acceptance: [{"criterion":"RFC-ASK-0026:AC09","outcome":"pass","revision":"c717845dd8c256899698a38e263d9997a88c7e8d","evidence":{"kind":"command","command":"python3 -B -m unittest skills/disk-hygiene/tests/test_disk_hygiene_archive.py -v","detail":"test_ac09_mounted_path_archive_strip_builds_salvage_offload_and_index_search and test_ac09_rsync_ssh_backend_end_to_end_with_mock_transport passed: verified copy -> SHA-256 manifest verification -> local removal for both mounted-path and rsync-ssh backends, --strip-builds excluding build/ and node_modules/ (default on for checkout/staging trees, off for historical/salvage bundles), salvage-bundle offload via --archive-salvage, and searchable JSONL ledger via archived --search --json/--text."}},{"criterion":"RFC-ASK-0026:AC10","outcome":"pass","revision":"c717845dd8c256899698a38e263d9997a88c7e8d","evidence":{"kind":"command","command":"python3 -B -m unittest skills/disk-hygiene/tests/test_disk_hygiene_archive.py -v","detail":"test_ac10_fail_closed_unmounted_low_space_unreachable_and_checksum_mismatch passed: verified fail-closed refusal leaving local source 100% intact and archive-index.jsonl unmodified on unmounted destination (require_mountpoint=true), insufficient headroom (min_free_bytes), unreachable rsync-ssh host, corrupted rsync-ssh transfer checksum mismatch, and corrupted mounted-path copy checksum mismatch."}}]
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
