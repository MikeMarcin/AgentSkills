# Shadow board service

Records what one fleet-wide board would decide, beside the Git boards that still make
every decision. Its answers grant nothing. The design, limits and proof required
before any switch are in [RFC-ASK-0036](../../docs/rfcs/RFC-ASK-0036-shadow-board-service.md).

**Current state:** the service, storage and client work locally. No board command
calls the client yet. Nothing is deployed, and no real project is enrolled.

| Part | Role |
|---|---|
| `board_service/rules.py` | Decisions and comparison with Git. No I/O |
| `board_service/store.py` | SQLite tables, one transaction per request |
| `board_service/server.py` | HTTP on loopback only |
| [board_client.py](../../skills/implement-rfc/scripts/board_client.py) | Client shipped with `implement-rfc` |

Requires Python 3.11 or newer and nothing else.

## Try it

From this directory, with a new private directory for `DATA`:

```sh
python3 -m board_service --data DATA add-project demo
python3 -m board_service --data DATA enroll laptop --project demo --seed --token-file laptop.token
python3 -m board_service --data DATA serve --port 8080
```

`enroll` writes the token once and stores only its hash. `revoke laptop` stops it at
once, including for a request already in progress.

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
| `unseen` | Git used an ID the service was never told about |
| `late` | Reported after the fact, so there was no decision to compare |
| `void` | The command failed for a local reason. Nothing to compare |
| `waiting`, `unreported` | No report yet, within or beyond 15 minutes |

Requests with unknown fields are refused, so card titles and text cannot be stored by
accident.

## Tests

```sh
python3 -B -m unittest discover -s services/board/tests
```

Clients and service run as separate processes. The recorded history in
`tests/duplicate_reservations.json` holds the 12 IDs that Git gave to two unrelated
pieces of work.
