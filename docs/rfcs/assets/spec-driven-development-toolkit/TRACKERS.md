# Keep an external tracker working

**Compatibility target.** No existing user needs to install, start or contact the proposed SQLite service. The verified external path is a personal Git tracker bound to a product checkout. The archived code also supports project mode. No third-party issue service was established by the materials reviewed. A later consumer may have additional providers. Inventory them before changing that consumer.

[Source audit](SOURCE_MAP.md#external-tracker-audit) · [Requirement](rfcs/RFC-DRAFT-0008-external-trackers.md) · [Draft receipts](DRAFT-CHECKS.json)

## Existing path without the service

Use the same versioned sample project and external tracker on both sides of a proposed upgrade. Record source, tracker and runtime identities and selected settings. Take before/after tree snapshots. Exclude credentials from logs. Keep private IDs and local paths inside the authorized fixture. These are the November snapshot's observational examples. Use real absolute paths for the capitalized placeholders.

```sh
python3 SKILL/scripts/personal_tracker.py --repo-root SOURCE --json status
python3 SKILL/scripts/project_config.py --repo-root SOURCE --json
python3 SKILL/scripts/issue_board.py --repo-root SOURCE --mode project validate --all --json
python3 SKILL/scripts/issue_board.py --repo-root SOURCE --mode personal --workflow-root TRACKER validate --all --json
python3 SKILL/scripts/milestone_plan.py discover --repo-root SOURCE --mode personal --workflow-root TRACKER --source-root PACK --json
python3 SKILL/scripts/milestone_plan.py check --repo-root SOURCE --mode personal --workflow-root TRACKER --source-root PACK --json
```

Use a configured project root for the project command. Use a distinct product root and an already configured tracker for personal inspection. A remembered binding should resolve automatically. A missing binding plus an explicit matching tracker allows observation without enrollment. Neither a failed status read nor a preset installation should run `init`. Confirm no runtime data appears inside source.

For a disposable **synthetic** personal project, use the existing first-use fixture and verify its initial binding, a second worktree with a distinct tracker lane, a second clone requiring explicit association, one-command project override, invalid binding refusal and a switched branch. Keep source and tracker commits and revisions separate. Run the installed tool's own tests first. In the saved snapshot these include `test_personal_binding` and `test_personal_lifecycle_public`, run from the skill's tests directory. Require existing tests to stay green before and after the proposed change. No service dependency may be introduced by the test setup.

## Identity and workflow round trips

| Exercise | Required comparison |
|---|---|
| Inventory the selected consumer | Record actual modes, provider and version, selector precedence, project identity, support for import and export, permissions, native IDs and link semantics. Preserve aliases and documented fallback behavior. Refuse ambiguity |
| Portable intake | In an authorized disposable fixture, take a small pack with two issues, a closeout, an external prerequisite and a typed plan. Confirm original → remapped → native identities, aliases, links, plan grouping and resume. Preserve a known pre-existing issue instead of creating a duplicate |
| Mid-work filing | File a separate outcome with the same title as an existing one and an independent request identity. Use the selected allocator. Replaying the operation cannot turn a title match into an ID match |
| Delivery and return | Export only where the provider supports it. Re-intake at the same destination and compare stable keys, links, supported metadata, original references, pending items and unresolved dependencies. When links cannot cross an audience, refuse or require declared redaction. Check unsupported cases explicitly |
| Work | Compare queue, inspect, search where available, guarded move, claim, human-pending park, actual acceptance, finish and history. Check tracker-only completion and private product commit recovery after interruption. Source remains free of private tracker data |
| Migration rehearsal | With writes frozen, project into a disposable candidate backend. Preserve the original tracker as the sole live writer. Compare IDs, high water, branches, links, decisions and pending recovery records. Abandon the candidate and resume through the original tracker. No dual write |
| Unsupported write | With read-only access, a switched pair or unknown native status, verify the denial and unchanged identities. No unsolicited migration, blind retry, local acceptance or substitute issue |

Keep `external_depends_on` intact using its documented repository-qualified references. A provider link does not verify the dependency. Test a missing handoff, a confirmed external completion commit and the local verification step.

## Capability tests

The following profiles describe proposed verification inputs. Only the first two correspond to the confirmed storage modes. Synthetic capability doubles exercise edge cases without asserting a named third-party provider exists.

| Profile | Expected truthful report | Test |
|---|---|---|
| Project Git board | Configured project writer and checkout guards | Read and move a fixture through the original route without SQLite. Require no promise of global atomicity |
| Personal external Git tracker | Tracker writer, guarded pair, source separated | Repeat on a second worktree. Reject another lane's private tracker. A private Git claim is no proof of remote exclusion |
| Conditional writer | Atomic claim only for the confirmed project, version and operation | Race distinct sessions. Exactly one winner, verified stale-worker refusal. If the race cannot be qualified, report unknown |
| Advisory assignment | Can assign, cannot guarantee exclusivity | Two callers see the same prior state. Preserve supported assignment and refuse an exclusive automation request |
| Read-only principal | Provider may support writes but caller cannot mutate | Reads still work. Record zero writes after a refused claim |
| Unknown or unavailable integration | Unknown or unavailable, with reason and last good observation time | Simulate lost create response. Resolve by original key or pause for reconciliation. No replacement writer or duplicate |
| Partial batch provider | Per-item outcomes, no blanket atomicity | Interrupt after the first item. Resume missing mappings only. A failed export must identify any loss |

**Evidence to retain.** Keep versioned before/after public command results, sanitized native-to-portable maps, per-operation capabilities and observed constraints, denied transitions, exact source/tracker revision pairs and recovery evidence. A missing adapter or unsupported operation is a visible boundary. The [checks](DECISIONS.md#checks-and-confirmation) separate these future tests from what ran against the saved tools.
