# Reversible rollout

The proposal ends with a rehearsal and a placement decision. The following sequence is for a later authorized operator. No deployment, live migration or real archive retirement is part of the draft.

## Installation checks

| Install | Public action to test | Deliberately absent |
|---|---|---|
| Authoring | Write a card and a normal spec diff | Writer service and project tracker |
| AgentDocs core | Scaffold twice, discover and validate | Curator, LFS, service, MASK and project-specific handbook |
| AgentDocs with Curator | Review a proposal over plain evidence files | Handbook scaffold, tracker and Hub |
| Attended Review | Publish locally, decide, recover handback, search | Planner, tracker, AgentDocs and shared service |
| Existing project or personal tracker | [Run the compatibility walkthrough](TRACKERS.md) | Shared SQLite service and any new provider |
| Coordination | Resolve a Git locator and race claims | Review host and repository-wide service credentials |
| Discovery and optimization | Produce the two record types | Board, archive and full preset |
| Optional preset | Enable explicit adapters, compare results, remove them | Unrequested packages and configuration changes |

Preview changes against the user's existing installation. Keep pre-existing paths, config and unrelated skills. Check missing optional readers and unknown record versions. Confirm removal retains user edits, source records, adopted plans and unresolved evidence. A disabled adapter must not quietly satisfy a dependency. Review the distribution inventory for personal details, raw review material, real endpoints and private repository defaults. Keep project examples in private qualification only.

## Switch one project

Only an explicit migration uses this procedure. Existing external trackers remain authoritative by default. Switching the selected storage root and switching the writer are different operations.

1. **Inventory with no writes.** Check the actual consumer, registered projects, existing ID formats, counters, reservations, burned numbers, branch and remote history, old links, claims, pending human work and interrupted imports. Compare against all known integrators and lanes. A shallow view, missing history beyond the configured bound or unmatched ownership is a blocker for that project. Do not infer an unused range from current files alone.
2. **Rehearse.** Snapshot the board, Git source identities, evidence and reservations. Produce a one-to-one path and state map in an isolated copy. Set the proposed next value for each key to at least the maximum of the known next values and every used or reserved number plus one. Preserve intentional gaps. Require explicit disposition for collisions. Check dependency and review links and blocked reasons. Reverse the export and compare before selecting a writer.
3. **Freeze one authority.** Quiesce writers, inspect uncommitted effects, preserve pending candidates and take a final consistent snapshot. Disable legacy allocation and status commands for that realm through the project adapter and operational controls. If stale installed clients can still publish conflicting state, stop. Apply the reviewed stable-path migration as an ordinary Git change. Establish an authority epoch and enable exactly one shared writer. Never dual-write or self-fail over. Explicitly rebind authorized work.
4. **Watch the first slice.** Monitor wrong project access, duplicate maps, stale transitions, unresolved Git bodies, durable receipts, incorrect handbacks and costs of manual intervention. Any duplicate ownership, lost receipt, unverified restore, private data exposure or wrong-revision decision stops advancement. Preserve evidence while investigating.
5. **Reverse safely.** Freeze shared writes, capture the latest consistent database and receipt journal and reconcile effects since cutover. Advance the epoch. Project all changed IDs, statuses, links, pending work and receipt references into a reviewable legacy export. Newly allocated numbers stay burned. An edge that the old board cannot express must become an explicit unresolved blocker with the original predicate preserved. Compare state and counters, restore protected paths through review and re-enable the prior writer only after the new one is fenced. On mismatch remain read-only.
6. **Recover from loss.** Restore the last verified backup into isolation. Compare durable operation receipts and publication references through the last acknowledged write, reconcile later effects and fence pre-restore sessions with a new epoch. Never reuse an ID or grant a fresh claim from a stale backup. If completeness cannot be established, preserve local work and keep affected shared writes closed.

## Where to run it

| Option | Appropriate test | Cost and deciding observation |
|---|---|---|
| Local SQLite API on loopback | First two-worktree test, single-user use and offline drafting | Lowest operational burden. It does not prove geographic reach or host resilience |
| Isolated process on a private NAS behind a scoped Tailscale route | A remote partner needs access and an operator already controls that route | Demonstrate only the intended application is reachable, no shares or administration access, separate storage and identity from Review Hub, restore and operator ownership |
| Isolated hosted pilot | Private network access or NAS isolation is unsuitable | Compare access controls, data residency, recurring cost, backup recovery and who can operate it. No paid or public endpoint is presumed |

Prefer the local pilot first. Evaluate a remote choice only after owner approval of users, roles, location and operations. Use application-level project authorization even on a restricted network. Give workers distinct sessions, reviewers selected reviews, coordinators explicit reassignment authority and integrators scoped landing rights. A transport account is insufficient. Keep the SQLite file local to the writer. Repository access stays with normal Git clients. Use authorized evidence projections, separate access controls, diagnostic redaction and exportable audit records.

**Decision packet.** Record environment and client versions, individual and repeated-operation latency, contention outcomes, time to restore, outstanding or lost operations, invalid decisions, manual recovery effort, loose and compressed evidence bytes, catalog growth, skipped and fetched payload bytes, search time and effort to support the chosen endpoint. Compare observations against the pilot owner's limits. Missing measurements remain unknown. Recommend the least costly feasible placement or record a no-go. No new index or storage tier until measured search or footprint justifies it.
