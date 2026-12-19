# Tracker compatibility observations

The selected provider is Git. Both project and external personal modes use
implement-rfc.project.v2 with implement-rfc.card.v1 and milestone-plan.v1.
No third-party service adapter or generic provider export is configured.
The shared pilot is separately invoked and owns only its disposable realm.

On macOS with Python 3.13.7 the installed baseline's binding, lifecycle and
board tests passed. The installed copy of test_milestone_public could not
locate its repository-only raw fixture. Running from the source tree provided
that fixture and passed. The source replay passed 49 tests using the same
four suites and test_filing before adding the capability matrix. Reproduce
from the implement-rfc tests directory with
`python3 -m unittest test_filing test_personal_binding test_personal_lifecycle_public test_issue_board test_milestone_public`.

- The public personal lifecycle tests exercised the remembered separate
  tracker, paired worktrees, explicit mode, wrong roots, queue, parked review,
  adoption, interrupted source commit and recovery. Product history remained
  separate. The public plan test resolved the same authored grouping in two
  consumers through symlinks. The private mapping remains with its tracker.
- The new filing exercise kept one UUID through reservation and publication
  retries, refused changed contents and gave a second same-title filing its own
  native ID. The project and personal trackers kept their existing prefixes.
  No broad export, provider-native opaque key transformation or automatic
  service fallback was attempted. Use Git and the retained plan source mapping
  within the existing audience. Refuse cross-audience or lossy transfer.
- The capability matrix is synthetic. Its conditional writer requires a
  scoped version match, write permission, exactly one race winner and stale
  refusal. Advisory, read-only, unverified and unreachable observations are
  insufficient. The real Git report refuses exclusive automation. The local
  SQLite pilot demonstrates compare-and-set only between its assigned clients.
  A remote service, hostile process isolation and cross-machine access
  remain outside this evidence.
