---
schema: "implement-rfc.card.v1"
id: "DRAFT-0007"
title: "Default BetterPullReview CPM_SOURCE_CACHE to per-user cache root"
status: "Backlog"
rfcs: ["RFC-DRAFT-0003"]
depends_on: []
metadata: {"target_repository": "BetterPullReview"}
---

# Default `BetterPullReview` `CPM_SOURCE_CACHE` to per-user cache root

## Scope and acceptance

Implement [RFC-DRAFT-0003](../rfcs/RFC-DRAFT-0003-bpr-shared-cpm-source-cache.md)
AC01–AC04 in the `BetterPullReview` repository (separate from `AgentSkills`):

- Remove hardcoded `"CPM_SOURCE_CACHE": "${sourceDir}/build/.cpm-cache"` from
  `CMakePresets.json`.
- Resolve `CPM_SOURCE_CACHE` in `cmake/AitoCpm.cmake` using CLI cache var >
  `ENV{CPM_SOURCE_CACHE}` > platform per-user `bpr-cpm-cache` root (matching
  `cmake/BprCompilerCache.cmake`) > `${CMAKE_BINARY_DIR}/_cpm-cache` fallback.
- Audit all `cmake/Bpr*Provider.cmake` files for lock-guarded downloads and
  build-dir-only extraction; verify offline mode, concurrent worktree configures,
  and per-worktree build/test isolation; update build/sandbox docs.
