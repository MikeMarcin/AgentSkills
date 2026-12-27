---
id: "RFC-ASK-0036"
title: "Prove a multi-machine board service in shadow beside the Git boards"
status: Implementing
---

# Prove a multi-machine board service in shadow beside the Git boards

## Problem and grounded current behavior

Board status lives in Git commits. `allocate` and `claim` in
[issue_board.py](../../skills/implement-rfc/scripts/issue_board.py) take a lock
inside one checkout and check only the refs that checkout has already fetched.
Another machine learns of a claim or reservation after a push and a fetch.

This has already failed. On 2026-12-26 the reservation receipts in the ten local
project repositories showed **12 IDs reserved twice for unrelated work**:

| Project | IDs reserved twice | Receipts |
|---|---|---|
| BetterPullReview | BPR-1386, 1387, 1388, 1801, 1817, 2058 | 1,174 |
| ManageAgentSkills | MASK-0098, 0099, 0129, 0138 | 57 |
| AgentSkills | ASK-0105, ASK-0211 | 98 |
| Seven others | none | 140 |

The two reservations were between 3 minutes and 8 days apart. Double claims leave
no comparable receipt, so their number is unknown.

[RFC-ASK-0028](RFC-ASK-0028-shared-state.md) designed the replacement: card text
stays in Git, one service owns IDs, claims and status. Its
[pilot](../../skills/implement-rfc/references/local-coordination.md) passes its
tests but cannot serve the fleet as built:

- It listens on Unix sockets for one OS account, with sessions fixed in a file.
- The whole project is one JSON value, returned in full by every call. Loading
  BetterPullReview's 2,697 cards gives a 1.1 MB reply per call.
- No board command calls it, and the migration code is a test fixture limited to
  one worktree and no RFCs.

The review hub already runs Python and SQLite in Docker on the owner's NAS, behind
its own Tailscale node, with per-machine tokens on its hosted producer endpoint.
This proposal reuses that deployment pattern.

## Proposed behavior and boundaries

### Git stays in charge

During the shadow period the Git board makes every decision. The service records
what it would have decided. Its answers grant nothing, and no skill or agent may act
on them. This keeps RFC-ASK-0028's rule of one live writer.

Shadowing is an explicit per-project setting. Projects without it send nothing and
behave exactly as today, as [RFC-ASK-0034](RFC-ASK-0034-external-trackers.md)
requires. Personal trackers are excluded.

For an enrolled project, `allocate`, `claim`, `finish`, `move` and individual filing
each make two calls:

1. **Before the Git write, ask.** The service answers from its own state: this ID,
   granted, or refused with a reason.
2. **After the Git write, report.** The client sends what Git actually did and the
   resulting commit. The service then adopts Git's result, so one disagreement does
   not cause later ones.

The service must never slow or break real work:

- The two calls together add at most 2 seconds. Any error or timeout is ignored by
  the board command.
- Exit codes, JSON output and Git contents are identical with the service up, down
  or returning garbage.
- Unsent reports wait in a private queue on that machine and are sent later, marked
  late. A late report counts toward coverage but never as evidence about a race.

### An independent check against Git

Hooks alone would hide any operation that bypassed them. A reconciler reads each
enrolled project's pushed main branch, rebuilds board state from Git and compares it
with the service. It runs on an enrolled machine with ordinary Git access. The
service process holds no repository credentials.

Every operation gets exactly one result:

| Result | Meaning | Counts against the service |
|---|---|---|
| Agree | Both made the same decision | No |
| Git conflict caught | Git allowed a duplicate that the service refused | No, this is the benefit |
| Wrong refusal | The service refused valid work | Yes |
| Wrong grant | The service allowed something invalid, or missed a duplicate | Yes |
| Unseen | Git changed and the service was never told | Yes, coverage gap |
| Unavailable | No answer in time | Yes, availability |

Differing ID numbers alone are not a disagreement if the service knew of an
unpushed reservation elsewhere. A person confirms each conflict, wrong refusal and
wrong grant before it is final. A report command prints totals and every open item
per project.

### The service

- **State machine.** Reuse the pilot's operation keys, immutable receipts, claim
  generations and epochs. Shadow decisions apply the Git board's own eligibility
  rules, plus exclusivity across machines. Store items as rows and return only the
  items asked for.
- **Unreported grants.** A grant that is never reported back stops blocking others
  after 15 minutes and is listed as unreported. This applies to the shadow period
  only: a real claim never expires on its own.
- **Transport.** HTTPS through its own Tailscale node, no public access and no
  published ports. Clients use only the Python standard library and must run on
  macOS, Linux and Windows.
- **Identity.** One revocable token per machine, scoped to named projects. Each
  request also names its worktree and agent session, so two agents on one machine
  are distinct. The server stores only token hashes.
- **Data held.** IDs, statuses, dependencies, commit and content hashes, machine and
  session names. No card titles, card text or source.
- **Git writer.** A separate container with no inbound network holds the repository
  keys and does all pushing. The service that answers requests cannot push.
- **Separation.** Own container, database, node and tokens. It shares nothing with
  the review hub except the NAS.

### Losing the service must not lose project state

Card text, specs and code stay in Git throughout. After a switch, the service would
be the live source for statuses, claims, ID counters, dependency state and links to
evidence. RFC-ASK-0028 protects those with database backups and a reverse export,
but the pilot implements both only as test fixtures. A backup alone also loses
everything since it was taken.

The database is therefore a rebuildable copy, and each project repository stays
self-contained. The lasting record is kept in four places:

1. **A `board-state` branch in the project repository.** The service is its only
   writer. Every accepted operation is pushed within 1 minute, batched when busy,
   with one small file per card plus the operation log. The branch shares no history
   with `main`, so it never conflicts with code. It contains no workflow files, so
   pushing it starts no CI.
2. **Checkpoints on `main`.** The service commits one generated file holding the
   complete board. It does so when a feature lands, once a day if anything else
   changed, and on request. An ordinary clone of `main` then carries a usable board
   that includes the latest landed feature.
3. **The machine that made the change.** Each client saves its request before sending
   and the full receipt afterwards, until a checkpoint on `main` covers it.
4. **Nightly database backups** on the NAS, for a faster restore.

If pushes to `board-state` stall for 15 minutes, every client response carries a
warning and the report shows it.

**What makes a checkpoint consistent.** It is written only if all of these hold:

- It is one database snapshot at one operation number, and it names that number and
  the matching `board-state` commit.
- Every card it calls landed exists, with the recorded content, in the `main` commit
  it builds on. Every landing it cites is an ancestor of that commit.
- Cards on unmerged branches are listed with their branch and commit.
- The push succeeds only if `main` has not moved. Otherwise the checkpoint is rebuilt
  on the new tip and checked again. It is never forced.

A failed check keeps the previous checkpoint and is reported.

**What counts as a feature landing.** The work is on `main` and it finishes either an
RFC or a card that belongs to no RFC. Finishing one card of a larger RFC does not
trigger a checkpoint. The checkpoint is a separate commit made just after the landing
is verified, and landings within 5 minutes of each other share one.

**Why not write every change to `main`?** It would be simpler, but every status
change would move `main` under whoever is pushing code. The noise is already high:
in the last 14 days, 361 of BetterPullReview's 820 commits on `main` and 64 of
AgentSkills' 268 touched only the issue board. A separate repository was also
considered and rejected, because a clone would no longer carry its own board.

**Public repositories.** AgentSkills, BetterPullReview, FindInMedia and
ManageAgentSkills are public. Everything pushed uses opaque machine and session
aliases. The alias list stays on the NAS and in its backups. Losing it loses only
the readable names.

| Failure | Effect after a switch |
|---|---|
| Service or home connection down | Current work continues. Status can be read from `board-state`, marked with its age. New claims, new IDs and status changes wait. |
| Database lost or NAS destroyed | Rebuild from `board-state` plus client receipts, on any machine that runs Docker. Claims are reissued before work resumes. |
| `board-state` deleted or damaged | Push it again from the database. |
| NAS and `board-state` both lost | Rebuild from the last checkpoint on `main` plus client receipts. |
| Service abandoned | Export the state to ordinary Git board folders and continue as today. |

Losing the NAS and the machine that made a change, both before the next push, can
lose that machine's last minute or so of status changes. It cannot lose anything
already pushed. Unpushed card text is as exposed to a lost laptop as it is today.

During the shadow period the Git boards are still complete, so none of this is needed
for safety. `board-state` is pushed anyway. Checkpoints are built and checked against
the real `main` but pushed only in the synthetic project, because the live Git board
is still writing to `main`.

### Deliberate race tests

Normal work produces few races: 12 known duplicate IDs in the whole history. Waiting
for them would prove little. A separate synthetic project on the deployed service
runs races from at least three real machines, one of them Windows, covering
simultaneous claims and reservations, lost replies, a client that disconnects while
holding a claim, a service restart mid-request and a restore from backup.

### Delivery order

1. Service, client and storage, tested locally with separate processes.
2. Board hooks, reconciler and report, tested on disposable repositories.
3. NAS deployment, machine enrollment and the race tests.
4. Shadow BetterPullReview and AgentSkills, then the other projects.
5. A decision packet for the switch.

Switching any project to the service is **outside this RFC**. It needs its own
approval, a real migration command and the reversal steps from the
[toolkit rollout](assets/spec-driven-development-toolkit/ROLLOUT.md).

## Decisions

**Settled by the owner, 2026-12-26:** build the multi-machine version, run it in
shadow beside the Git boards, and prove it before switching.

**Settled by the owner, 2026-12-27:**

- The service runs on the NAS, owned by this repository. The implementation adds a
  narrow exception to the "No daemon, fleet sync" rule in `AGENTS.md`. The board
  service is down whenever the NAS or the home connection is.
- Losing the service must not lose project state.
- Project repositories stay self-contained: a `board-state` branch for every change
  and consistent checkpoints on `main`, daily and when a feature lands.

**Open.** Each has a recommendation; none is approved.

| Question | Recommendation | Blocks |
|---|---|---|
| D3. What proves it works? | See the gate below. | Step 5 |
| D4. May the NAS hold keys that can write to the project repositories? | Yes, one revocable deploy key per repository. GitHub's free plan cannot limit a key to one branch in a private repository, so a compromised NAS could write to `main` there. | Step 3 |

**Proposed gate (D3).** One unbroken window of at least 14 days covering at least 200
real operations from at least three machines, with:

- zero wrong grants and zero wrong refusals
- zero unseen operations after reconciliation
- answers in time for at least 99% of operations
- every deliberate race test passing on the final version
- both rebuilds without the NAS, its database or its backups (RFC-ASK-0036-AC07)
- one export back to ordinary Git boards (RFC-ASK-0036-AC08)

A behavior change to the service restarts the window. AgentSkills and
BetterPullReview together made about 300 board commits in the past 14 days, so 200
is reachable.

## Acceptance

- **RFC-ASK-0036-AC01** — With shadowing on, every board command gives the same exit code, output
  and Git result when the service is healthy, unreachable, slow or returning invalid
  data. Added time stays within 2 seconds.
- **RFC-ASK-0036-AC02** — A project without the setting makes no network request and creates no
  new files.
- **RFC-ASK-0036-AC03** — Replaying the 12 historical duplicate reservations in time order from
  two clients makes the service refuse or renumber the second of each. Git's
  original result is recorded as a conflict caught.
- **RFC-ASK-0036-AC04** — From three real machines including Windows, simultaneous claims on one
  card produce one winner in every round. A lost reply, a restart and a stale client
  never produce a second.
- **RFC-ASK-0036-AC05** — A board change made without the hooks is reported as unseen. A
  deliberately wrong service answer is reported as a wrong grant or wrong refusal.
- **RFC-ASK-0036-AC06** — A machine's token cannot read or write another project, and stops working
  once revoked. The service is unreachable from outside the tailnet and the stored
  data contains no card titles or text.
- **RFC-ASK-0036-AC07** — With the database and its backups deleted, a different machine rebuilds
  the service from `board-state` and client receipts. A second rebuild, with
  `board-state` deleted too, uses the last checkpoint on `main` and client receipts.
  In both, every acknowledged operation is present, IDs do not repeat, claims made
  before the rebuild are rejected, and the result matches Git.
- **RFC-ASK-0036-AC08** — With the service stopped, a machine can still list every card's last
  known status and its age. Exporting that state produces a valid ordinary Git board.
- **RFC-ASK-0036-AC09** — Landing a feature produces a checkpoint that includes it. While another client pushes code to `main` continuously, checkpoints land
  without a forced push or a lost commit. A checkpoint that cites a card or landing
  missing from `main` is refused. Pushing `board-state` starts no CI run.
- **RFC-ASK-0036-AC10** — Each project in the fleet is shadowed or listed with the reason it is not,
  and a decision packet reports the measured results against the gate, including any
  that failed.

## Work

- [ASK-0213](../issues/30-in-progress/ASK-0213-board-service.md) · Serve one fleet-wide board state to several machines
- [ASK-0214](../issues/10-backlog/ASK-0214-board-git-record.md) · Keep the board recoverable from Git alone
- [ASK-0215](../issues/10-backlog/ASK-0215-board-hooks.md) · Compare every board command with the service
- [ASK-0216](../issues/10-backlog/ASK-0216-board-deploy.md) · Run the service on the NAS and race real machines
- [ASK-0217](../issues/10-backlog/ASK-0217-board-shadow.md) · Shadow the fleet and report against the gate
- [ASK-0218](../issues/10-backlog/ASK-0218-close-shadow-board.md) · Close the shadow board service

Adopted from [the draft](drafts/RFC-DRAFT-0006-shadow-board-service.md).
