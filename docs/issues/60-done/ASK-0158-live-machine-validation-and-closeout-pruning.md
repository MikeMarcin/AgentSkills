---
schema: "implement-rfc.card.v1"
id: "ASK-0158"
title: "Live-machine validation and closeout for RFC-ASK-0026"
status: "Done"
rfcs: ["RFC-ASK-0026"]
depends_on: ["ASK-0155", "ASK-0156", "ASK-0157"]
closeout_for: ["RFC-ASK-0026"]
metadata: {"milestone_plan":{"id":"agentic-disk-hygiene","path":"docs/rfcs/plans/agentic-disk-hygiene/milestone-plan.json"},"imported_from":"DRAFT-0006"}
acceptance: [{"criterion":"RFC-ASK-0026:AC01","outcome":"pass","revision":"f82acfa198b30300da7412129637d9fc3990a420","evidence":{"kind":"command","detail":"python3 -B -m unittest discover -s skills/disk-hygiene/tests -p 'test_*.py' -v (19/19 OK): plan_hash determinism, set-level APFS clone math, and mismatch refusal verified"}},{"criterion":"RFC-ASK-0026:AC02","outcome":"pass","revision":"f82acfa198b30300da7412129637d9fc3990a420","evidence":{"kind":"command","detail":"test_disk_hygiene_prune.py: TOCTOU live, dirty, and symlink-escape precondition re-checks fail closed without mutations"}},{"criterion":"RFC-ASK-0026:AC03","outcome":"pass","revision":"f82acfa198b30300da7412129637d9fc3990a420","evidence":{"kind":"command","detail":"test_disk_hygiene_prune.py: hard refusal on live-protected and bounded-cache targets; dirty/unmerged worktrees require explicit per-item selection"}},{"criterion":"RFC-ASK-0026:AC04","outcome":"pass","revision":"f82acfa198b30300da7412129637d9fc3990a420","evidence":{"kind":"command","detail":"test_disk_hygiene_prune.py: Git-native worktree prune, worktree remove (including 0-byte worktree), and unregistered orphan cleanup verified"}},{"criterion":"RFC-ASK-0026:AC05","outcome":"pass","revision":"f82acfa198b30300da7412129637d9fc3990a420","evidence":{"kind":"command","detail":"test_disk_hygiene_prune.py: compact source-only salvage bundle (excluding builds) with manifest TTL expiry reclassification verified"}},{"criterion":"RFC-ASK-0026:AC06","outcome":"pass","revision":"1621ff212473778a4078bdc9b87c9e908b8e9c78","evidence":{"kind":"observation","detail":"Owner-attended live-machine scan + plan --tier safe-durable --dry-run (359 actions, 28.17 GiB private reclaim, 604.5 MiB external APFS clone warning, bounded caches and live worktrees protected) followed by owner-approved apply --approve-plan 89f7c102161c3d35cdc3dcda390fb9a1a5485e56946a646f52f3687a87d8ddb7: 355/359 applied freeing 26 GiB immediately (134 GiB -> 160 GiB free), 1 live TOCTOU grace-window block verified, 3 read-only fixture dirs reported honestly; personal rsync-ssh cold-archive destination verified reachable with rsync and sha256sum"}},{"criterion":"RFC-ASK-0026:AC07","outcome":"pass","revision":"1621ff212473778a4078bdc9b87c9e908b8e9c78","evidence":{"kind":"command","detail":"test_disk_hygiene_watch.py: low-headroom, rapid-growth, stale-worktree alert triggers, quiet-window deduplication, and zero workspace mutations verified"}},{"criterion":"RFC-ASK-0026:AC08","outcome":"pass","revision":"1621ff212473778a4078bdc9b87c9e908b8e9c78","evidence":{"kind":"command","detail":"test_disk_hygiene_watch.py: watch --render-schedule launchd/cron/prompt outputs valid non-daemon plist without writing to ~/Library/LaunchAgents/"}},{"criterion":"RFC-ASK-0026:AC09","outcome":"pass","revision":"c717845dd8c256899698a38e263d9997a88c7e8d","evidence":{"kind":"command","detail":"test_disk_hygiene_archive.py: copy -> SHA-256 manifest verify -> delete, --strip-builds, and archive-index.jsonl / archived --search --json verified"}},{"criterion":"RFC-ASK-0026:AC10","outcome":"pass","revision":"c717845dd8c256899698a38e263d9997a88c7e8d","evidence":{"kind":"command","detail":"test_disk_hygiene_archive.py: fail-closed refusal on unmounted target, low destination space, unreachable SSH/rsync, and checksum mismatch leaving source intact"}}]
---

# Live-machine validation and closeout for RFC-ASK-0026

RFC_BASE_SHA: 05d86be0f0feeeda97bc264b37f09748ad2d9208

Planned local cards: ASK-0155, ASK-0156, ASK-0157, ASK-0158.

## Frontier

- Complete: `ASK-0155` (AC01–AC05, impl `f82acfa198b30300da7412129637d9fc3990a420`),
  `ASK-0157` (AC09–AC10, impl `c717845dd8c256899698a38e263d9997a88c7e8d`),
  `ASK-0156` (AC07–AC08, impl `1621ff212473778a4078bdc9b87c9e908b8e9c78`), and
  owner-attended live-machine validation (`AC06`) on the owner's macOS host.
- Live validation note: `scan` + `plan --tier safe-durable --dry-run` produced a
  359-action plan (`28.17 GiB` private reclaimable, `604.5 MiB` external APFS
  clone warning) while keeping all bounded caches (`29.30 GiB`) and live
  worktrees protected; owner-approved `apply` executed 355/359 actions cleanly
  (freeing `26 GiB` immediately on the Data volume, `134 GiB` -> `160 GiB` free),
  fail-closed blocked 1 target that entered the recent-activity grace window
  between `plan` and `apply`, and honestly reported 3 permission-denied read-only
  test-fixture dirs.
- Companion cross-repo handoff (`RFC-DRAFT-0003`): imported and closed as
  `RFC-BPR-0137` (`Auto-Verified`, `BPR-2544`/`BPR-2545`) in the companion
  repository.

## Scope and acceptance

Close out [RFC-ASK-0026](../../rfcs/RFC-ASK-0026-disk-hygiene-pruning-declutter-and-watch.md)
by verifying AC01–AC10 together, including the owner-attended live-machine
validation (AC06) against the untouched host clutter left from the 2026-12-07 audit
(covering both durable deletion and optional cold-archive offload).
Baseline and evidence come from authorized execution.

| Criterion | Check | Outcome | Implementation commit |
|---|---|---|---|
| AC01 | `python3 -B -m unittest discover -s skills/disk-hygiene/tests -p 'test_*.py' -v` (`test_disk_hygiene_prune.py` set-level APFS clone math + `plan_hash` mismatch refusal) | PASS | `f82acfa198b30300da7412129637d9fc3990a420` |
| AC02 | `test_disk_hygiene_prune.py` (TOCTOU live, dirty, and symlink-escape fail-closed precondition re-checks between `plan` and `apply`) | PASS | `f82acfa198b30300da7412129637d9fc3990a420` |
| AC03 | `test_disk_hygiene_prune.py` (hard refusal on `live-protected` and `bounded-cache`; dirty/unmerged worktrees require explicit per-item selection) | PASS | `f82acfa198b30300da7412129637d9fc3990a420` |
| AC04 | `test_disk_hygiene_prune.py` (Git-native `worktree prune`, `worktree remove` incl. 0-byte worktree, and unregistered orphan dir cleanup) | PASS | `f82acfa198b30300da7412129637d9fc3990a420` |
| AC05 | `test_disk_hygiene_prune.py` (`salvage-and-remove-worktree` compact bundle/patch/untracked archive excluding builds + manifest TTL expiry reclassification) | PASS | `f82acfa198b30300da7412129637d9fc3990a420` |
| AC06 | Owner-attended live-machine `scan` + `plan --tier safe-durable --dry-run` + owner-approved `apply --approve-plan 89f7c102161c3d35cdc3dcda390fb9a1a5485e56946a646f52f3687a87d8ddb7` against untouched host clutter (`355/359` applied, `26 GiB` freed immediately, live worktrees & bounded caches protected, `1` live TOCTOU block verified) + personal NAS `rsync-ssh` cold-archive config verified reachable | PASS | `1621ff212473778a4078bdc9b87c9e908b8e9c78` |
| AC07 | `test_disk_hygiene_watch.py` (`watch --check --json` low-headroom, rapid-growth, stale-worktree triggers, quiet-window deduplication, zero workspace mutations) | PASS | `1621ff212473778a4078bdc9b87c9e908b8e9c78` |
| AC08 | `test_disk_hygiene_watch.py` (`watch --render-schedule launchd/cron/prompt` valid plist referencing installed script without touching `~/Library/LaunchAgents/`) | PASS | `1621ff212473778a4078bdc9b87c9e908b8e9c78` |
| AC09 | `test_disk_hygiene_archive.py` (`archive-and-remove` copy -> SHA-256 manifest verification -> delete, `--strip-builds`, `archive-index.jsonl` + `archived --search --json`) | PASS | `c717845dd8c256899698a38e263d9997a88c7e8d` |
| AC10 | `test_disk_hygiene_archive.py` (fail-closed refusal on unmounted target, low destination space, unreachable SSH/rsync, and checksum mismatch leaving source intact) | PASS | `c717845dd8c256899698a38e263d9997a88c7e8d` |
