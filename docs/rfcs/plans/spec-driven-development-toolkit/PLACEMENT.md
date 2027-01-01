# Placement and recovery decision

**Keep the pilot local. Do not deploy or switch a live writer.** A foreground
SQLite process with private Unix sockets served the synthetic single-account
course. The existing project and personal Git trackers keep their authority.
No remote access or operational budget was supplied. The results below
establish a local rehearsal only.

| Choice | Evidence and outstanding cost |
|---|---|
| Local worktrees | Two processes, one writer, one winning claim and an actual partial human handback. No hosting expense was incurred. An operator still has to start the process, maintain private backups, reconcile interrupted operations and check handbacks. |
| Isolated NAS behind an approved private route | Untried. A remote trial would need application-only reachability, independent project and review permissions, separate storage from Hub, a recovery owner and a measured support budget. No route, machine or credentials were selected. |
| Isolated hosted service | Untried. Identity isolation, location, residency, ongoing cost, backup recovery and operator coverage are unknown. No public endpoint or paid service was used. |

## Local observations

macOS 26.6.2 arm64, Python 3.13.7, SQLite 3.50.4, Git 2.50.1. Run
`python3 -m unittest test_legacy_rehearsal` from the implement-rfc tests
directory. Measurements below are from one completed course at `c9557fa`,
including local CLI process startup for client calls. They carry no latency
or durability guarantee.

| Operation | Observation |
|---|---|
| One new shared reservation | 53.03 ms |
| Ten successive reader processes | 49.96 ms median, 51.06 ms maximum |
| Verified backup to isolated SQLite copy | 1.13 ms for copy and comparison, excluding source backup, restart and operator review |
| Reverse export | 716.65 ms including comparison, Git commit, validation and first new allocation |
| Final database and separate reconciliation record | 16,384 and 8,903 bytes respectively |

The [two-worker run](PILOT.md) discarded the winning response. Replaying
after reassignment showed two distinct facts. Four stale writes failed.
A disconnected client saw unknown ownership on a snapshot about 0.115 seconds
old. The operator had to inspect local effects, explicitly reassign once
and reconcile one lost delivery acknowledgement. One recovery decision was
accepted and the timestamp choice stayed pending. No accepted operation
was lost in the checked runs. There was no evidence of a landing. A reader
could not allocate and a different recipient could not search the inbox.
Service and review directories were owner-only. Session roles and recipient
labels assume a trusted account. Isolation from a hostile process sharing
the account, a different OS login and network clients remains unverified.

## Recovery and reversal

The [switch exercise](../../../../skills/spec-toolkit-core/tests/test_legacy_rehearsal.py)
refused incomplete history and an unreconciled owner. It held the old Git
writer lock, staged stable bodies separately, verified the reverse map and
then enabled the selected store. Legacy allocation and moves failed while
it held authority. The fixture reconciled an active claim explicitly. A
reservation burned APP-0006 and the new writer published APP-0007.

A backup taken before later writes failed comparison. With writes stopped,
the verified copy retained all six acknowledged operations, pinned bodies
and both pending reviews. The restarted store advanced its epoch and
rejected stale authority. An older reservation receipt still matched.
A missing row blocked reversal. Freezing the writer blocked another write.
The reverse projection retained the original reservations, recorded the
completed item, kept both pending cases parked and preserved an unsupported
landing predicate as a blocker. Only after comparison did the old allocator
issue APP-0008. The first development run had compared the proposed new
card to the frozen counter. The corrected preview checks the projected
range and validates the full restored board again before releasing the lock.

The [separate archive experiment](HISTORY.md) measured a larger compressed
footprint than the tiny loose sample. Retain loose evidence unless scoped
history search warrants the extra cost. No production retirement is approved.

## Installation and limits

MASK 0.3.0 at `1f5e9b7` exercised the [committed bundle](../../../../skills/spec-toolkit-core/tests/verify_toolkit.py)
at `6c62cb7` with a disposable bare source and isolated home. Each of the
six cores installed alone. Adding all eight packages and removing that bundle
retained the independent AgentDocs selection, custom rules, tracker settings,
private policy and fixture records. Status was healthy after both changes.
The qualification guard compared four live declaration files successfully.
Previewing the actual pilot draft, plan, snapshot and handback recovered
their formats and exact digests. The preflight leaves substantive evidence
verification to each producer. A running agent's discovery or host reload
was outside this check.

Before any real trial the owner would need to choose the project, operators,
roles, service location, recovery objectives, acceptable support costs,
retention and removal policy. Rehearse on the selected infrastructure and
stop for any conflicting owner, missing receipt, mismatched candidate,
unverified restore or disclosure. No host, user, permission, provider or
retention setting changed in this decision.
