# Private local pilot

Use only for an explicitly selected, isolated synthetic project. The Git board
remains the default everywhere else. This course requires POSIX Python 3.11+,
Git and a private temporary directory. It uses one local SQLite authority,
one private Unix socket per session, and a trusted repository adapter. The OS
account owns all session sockets. The roles fence cooperative clients within that
account. They cannot isolate hostile processes or other people using the same
account. Do not expose the sockets or database over a network.

From a source checkout with author-issue and attended-review available, run
`python3 tests/local_pilot.py prepare NEW_DIRECTORY` with a short absolute path.
Keep the directory private. It contains two worktrees, the dedicated service
configuration and database, operation journals, trace, review state, inbox,
registry and offline HTML. Each client uses an explicit session socket. The
service stops when the command exits. Use the producer's offline flow to return
the actual decisions and Hand Back. Only then run
`python3 tests/local_pilot.py consume SAME_DIRECTORY`. Inspect and retain both
the reviewed document and the pending answer. Scripted tests prove wiring only.

For individual operations run `python3 scripts/shared_board.py --help`. Start
`serve PRIVATE_DIRECTORY` in the foreground with a local config.json like

```json
{"realm":"lab","project":"demo","prefix":"APP","next":{"issue":1,"rfc":1},
 "sessions":{"a":"worker","b":"worker","audit":"coordinator","c":"reader"},
 "integration":"refs/heads/main"}
```

The pilot also binds `review` to the producer origin, review and session.
Keep that selection fixed. Never put private paths or journals in product Git.
Address each command to its assigned socket, e.g. `read PRIVATE_DIRECTORY/a
--snapshot NEW_FILE`. Supply a fresh `--key KEY --journal NEW_PATH` per mutation.
After interruption use `lookup SOCKET --key KEY`, then `replay SOCKET --journal
SAVED_PATH` only for the identical request. Compare the immutable receipt with
current ownership. An offline snapshot has an age and grants no authority.

1. `reserve` with `--source` pointing to a saved individual draft or extracted
   packet with one root plan and a closed set of Backlog issues under issues/
   and optional proposals under rfcs/. Keep source bytes immutable. Run
   `render` with the same source and `--output TOPIC_CHECKOUT`. Inspect links and
   commit the generated files on the topic. The trusted second reader runs
   `publish --source SOURCE --root READER --ref refs/heads/topic --commit SHA`.
   Missing objects keep the reservation pending. Repair against the same map
   or have the coordinator retire by namespace with a reason.
2. Use `resolve --id ID --root READER` and inspect the pinned bytes. For claims
   and subsequent writes supply that ID, reader and the last verified
   `--snapshot FILE`. Refresh after each mutation. Release relinquishes ownership.
   Pause, submit, attach and finish need `--evidence REFERENCE`. Only after
   reconciling outstanding effects may the coordinator reassign with `--to`
   and `--reason`, revise to a new pinned ref and commit, or rotate the epoch
   with restore before reconnecting clients to a restored store.
3. Legacy dependencies require Done. Body metadata may add `edges` entries
   with `target`, `kind` (review or landing) and `candidate` (document SHA-256).
   The coordinator checks the latest native handback and imports `review` with
   `--candidate ID --evidence HAND_BACK_JSON --reason TEXT`. Import withdrawals
   before continuing affected work. For `landing`, verify actual checks, then
   pass the integration ref, resulting commit, `--path`, evidence and reason.
   Stop affected writes when evidence cannot be refreshed. This local adapter
   does not poll the origin, merge, or prove the content of check reports.

## Rehearse the writer switch

From a source checkout with the companion draft tool, run
`python3 -m unittest test_legacy_rehearsal` in the tests directory.
The course accepts no project argument. It creates an isolated single-prefix
Git board, its own temporary service and separate staging repository. It
requires complete history, reconciled owners and a clean single worktree.
Keep production enrollment and remote publication out of this exercise.

The course holds the legacy board lock across the switch. Only the selected
store can serve its verified seed while that lock contains the reviewed
configuration digest. Read the reverse projection before enabling writes.
Compare the full journal, high water, locators, original paths, pending
candidates and reservations before restoring. Advance the epoch before
resuming workers. Preserve unrepresentable edges as explicit blockers.
Stop the service and compare the projected board before releasing the
legacy lock. A mismatch leaves the fixture frozen until disposal.

This cooperative test cannot fence arbitrary Git writes, other clones,
old adapters or a hostile local user. Multiple prefixes, distributed clients,
external tracker migrations and real writer selection remain unqualified.
