# Shadow board service

Records what one fleet-wide board would decide, beside the Git boards that still make
every decision. Its answers grant nothing. The design, limits and proof required
before any switch are in [RFC-ASK-0036](../../docs/rfcs/RFC-ASK-0036-shadow-board-service.md).

**Current state:** it runs on the owner's NAS and shadows this repository. The board
commands call it for enrolled projects. [Running it on a NAS](deploy/README.md) covers the container, the owner's steps
and the races between real machines.

| Part | Role |
|---|---|
| `board_service/rules.py` | Decisions and comparison with Git. No I/O |
| `board_service/store.py` | SQLite tables, one transaction per request |
| `board_service/server.py` | HTTP on loopback only |
| `board_service/backups.py` | One verified copy a day, and the way back to one |
| `board_dashboard/` | Read-only status page, in a container of its own |
| [deploy](deploy/README.md) | Container, Tailscale node and the script the owner runs on the NAS |
| `race/` | Races between real machines, and the rebuilds that follow |
| [board_client.py](../../skills/spec-toolkit-core/scripts/board_client.py) | Client. It and the next two belong to the [spec-toolkit-core](../../skills/spec-toolkit-core/README.md) skill |
| [board_git.py](../../skills/spec-toolkit-core/scripts/board_git.py) | Saves the board to the project's repository, and reads it back |
| [board_shadow.py](../../skills/spec-toolkit-core/scripts/board_shadow.py) | Hooks for the board commands, comparison with `main`, and the report |

Requires Python 3.11 or newer and nothing else.

## Try it

From this directory, with a new private directory for `DATA`:

```sh
python3 -m board_service --data DATA add-project demo
python3 -m board_service --data DATA enroll laptop --project demo --seed --token-file laptop.token
python3 -m board_service --data DATA serve --port 8080
```

`enroll` writes the token once and stores only its hash. For a machine elsewhere, run
`board_shadow.py token` on it and give the hash to `register`, so the token never travels.
`revoke laptop` stops it at once, including for a request already in progress.

## How an operation works

1. The client saves its question, then asks. The first machine to ask for a card or
   an ID gets it. Others are told who is ahead of them by operation number.
2. The Git command runs exactly as it would have.
3. The client reports what Git did. The service compares, then follows Git.

A grant that is never reported stops blocking others after 15 minutes. Repeating a
request with the same key returns the original answer plus the current owner. Reusing
a key for different content is refused.

| Result | Meaning |
|---|---|
| `agree` | Same decision |
| `conflict` | Git accepted something another machine already had |
| `wrong-refusal` | The service refused valid work |
| `wrong-grant` | The service allowed something Git refused, or let a duplicate through |
| `unseen` | Git changed and the service was never told |
| `late` | No answer in time, so there was no decision to compare |
| `imported` | A card written by hand under a number the service gave out, or a change made before enrollment |
| `void` | The command failed for a local reason. Nothing to compare |
| `waiting`, `unreported` | No report yet, within or beyond 15 minutes |

Requests with unknown fields are refused, so card titles and text cannot be stored by
accident.

## Enroll a project on a machine

Enrolling a real project needs the owner's explicit approval. Each machine has one
private file, `~/.implement-rfc/board/settings.json`:

```json
{"url": "https://board.example", "token_file": "board.token",
 "projects": {"my-project": {"checkpoints": "check", "save": true}}}
```

The project name is the one in its `project.json`. The token path is relative to the
settings file. `checkpoints` is `check` or `push`, and only the synthetic project pushes.
`"save": false` stops the background pushes to `board-state`. One machine then runs
`board_shadow.py enroll`, which uploads the board on `main` as the starting point.

From then on `allocate`, `claim`, `finish`, `move` and filing ask before they act and
report afterwards. Their output, exit code and Git result do not change, and they wait
at most two seconds. A project that is not listed sends nothing and writes nothing.
Personal trackers are never compared.

After each command a background process delivers waiting reports, saves to Git and, at
most once an hour, compares the service with `main`.

| Command | Effect |
|---|---|
| `report` | Totals, the share answered in time, and everything still open |
| `settle NUMBER RESULT --reason WORDS` | Records your decision on one open item. The first result stays in the log |
| `reconcile` | Compares with `main` now |
| `sync` | Does all the background work now |

**How unseen changes are found.** `reconcile` reads each commit on `main` since the last
time and matches every card move and reservation to one report. A move left over was
made without the board commands. Work reported but not on `main` yet is listed as ahead,
not as a mistake. If the missing report arrives later, the finding closes as `late`.

`move`, `allocate` and filing change files and leave the commit to their caller. They
are reported as written, and matched once somebody commits them.

## The record in Git

The database is a copy that can be rebuilt. The service never touches a repository.
Client machines run `board_git.py`:

| Command | Effect |
|---|---|
| `save` | Pushes every operation Git lacks to the `board-state` branch, one commit each, then checks whether a checkpoint is due |
| `land` | Sends finished work to `main` with the checkpoint that includes it, in one push |
| `status` | Lists each card's last known status and age. Needs no service, and works offline from the last copy |
| `export` | Writes the board as ordinary lane folders on a new local branch |
| `dump` | Collects what a new service needs |

Both `save` and `land` push `board-state`. They push to `main` only with `--push-main`.
Without it they build and check the checkpoint and stop, which is the rule for real
projects during the shadow period.

- Nothing is ever forced. If `main` or `board-state` moves first, the work is redone on
  the new tip. If it keeps moving, the command gives up and the next action retries.
- The working tree, index, local branches and `origin/*` are not touched. Private
  copies are kept under `refs/board/`.
- A checkpoint is refused if it calls a card Done that `main` does not have. The
  previous one stays. A refusal never holds back the finished work itself.
- After a squash or rebase the reported commit is gone, so the checkpoint cites the
  commit on `main` that holds the finished card.
- The log holds only aliases for machines, worktrees and sessions, in every project.
  `aliases` on the service host shows the machine names.
- Git history that disagrees with the service is an error for a person to settle. An
  edited or deleted `board-state` is put back by the next `save`.

## Rebuild a lost service

1. On any machine with the repository, run `board_git.py dump --source board-state
   --output board.json`. If that branch is gone, use `--source checkpoint`.
2. On the new host, run `restore board.json`, `enroll` every machine again, and start
   the service. It refuses ordinary requests until step 4.
3. On each machine, run `board_client.py ... recover`. This sends the operations that
   machine was told about but that never reached Git.
4. On the host, run `finish-restore PROJECT`. It lists any operation still missing and
   stops, so check for a machine you forgot. `--accept-gaps` continues without them.

Every claim made before the rebuild ends, and its owner must claim again. New IDs start
above every number found in Git, in the log or in an earlier offer.

For a faster restore, `backup FILE` makes a verified copy of the running database, and
`serve --backups DIRECTORY` makes one a day. With the service stopped, `restore-backup FILE`
goes back to one. Operations since that copy are not in it, so continue at step 3 above.

## Tests

```sh
python3 -B -m unittest discover -s services/board/tests
```

Clients and service run as separate processes. The recorded history in
`tests/duplicate_reservations.json` holds the 12 IDs that Git gave to two unrelated
pieces of work.
