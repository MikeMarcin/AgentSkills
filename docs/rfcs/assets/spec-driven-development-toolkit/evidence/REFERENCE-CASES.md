# Private qualification references

Keep these source-specific cases in the private review packet. Public examples should use invented project names, paths, numbers and identities. Evidence recorded here describes an earlier snapshot. It does not demonstrate a running Curator or a new performance result.

## Backend change

**Test input.** Create an explicitly synthetic, earlier note saying that GNS is unavailable. Pair it with an older but still valid note about a different feature. The first note is a test of stale reasoning, not a claim that this specific statement was found in a historical tracker.

**Source observation.** The saved SnapTrack `CMakeLists.txt` contains `SNAPTRACK_BUILD_TRANSPORT_GNS`, default OFF (line 44), requires the transport layer (99–100), includes the backend conditionally (355–356) and marks enabled conformance experimental (539–541). `modules/transport-gns/docs/README.md` and `src/SnaptrackTransportGns.cpp` supply the optional module documentation and source. This establishes the optional implementation in that snapshot. It does not establish enablement in any selected product.

**Expected retrieval.** For a query about backend support at the later revision, return optional GNS with conditions and citations. A query about this build requires actual build evidence. Mark the broad old absence claim superseded only where contradicted. Keep the older control and the negative result with their conditions. History must still recover the old note and replacement relation.

## Receiver result

**Find it with** `receiver sparse changes 2048`, `20 sparse updates` or the workload name. Require no chat URL, card number or author identity. Resolve the recorded experiment before interpreting the speedup.

| Field | Saved observation |
|---|---|
| Experiment | 15 October 2026, `state/receive_sparse/subjects:2048/change_percent:1`. FullMirror public receiver over synthetic state, 2,048 resident subjects, 20 sparse changes, 16 retained publications |
| Source | `code/snaptrack_replication/docs/state-workload-benchmark-results.json`, matching benchmark's `abba_confirmation`, and `state-workload-benchmarks.md` lines 141–163 and 267–285 |
| Baseline | `31b74eaeccf67309726782b84c1e1688e2b2bc36`. The receipt identifies the changed receiver by content fingerprint, not a candidate commit |
| Conditions | Apple M4 Pro, arm64, Clang 23.1.1, optimized build, active developer host. CPU medians over six observations per side, before → after → after → before |
| Measured | **20.9185 ms → 1.3013 ms**, approximately **16.08×**. The other seven-repeat series was 20.4953 → 1.2305 ms. Do not mix the two populations |
| Limits | Single benchmark of a pre-populated synthetic receiver. No game-frame, network, external-model or all-workload acceleration follows |
| Lifecycle | At the recorded audit all seven task files were uncommitted and unstaged. No human approval or subsequent landing is inferred. The later landing-verification heading alone is insufficient |
| Why recheck | `receive-followup-benchmarks.md` describes changed retention and insertion paths and different workloads. Remeasure under a comparable profile before making a current claim |

The [receipt](../DRAFT-CHECKS.json) recomputes both CPU medians from saved samples. It makes no assertion about a live build. A search result should expose the conditions and lifecycle together, even if the original change never reached an integration branch.
