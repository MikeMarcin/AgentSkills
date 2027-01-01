# Threaded (opt-in prototype)

The current session is the coordinator. Plan from the approved spec change
and the live board. Keep the mandate, branch, tracker, selection, binding,
verification and integration here. Each ordinary whole card gets one new
top-level T3 thread in its own worktree. No subagents, nested workers,
provider substitution or fallback writer. Run one card at a time.

**Safety stop.** On any safety restriction, stop autonomous dispatch across
the run immediately. Preserve the original card and decision for human review.
Use `safety-stop --card ID` on an active assignment if the restriction was
reported outside the structured return. Keep the hold even if moving the
card fails. Never retry, reword, reassign, switch providers, start a new
thread or use quota fallback to get around a refusal. Ambiguous refusals
and unknown effects also need human review. There is no automatic reset.

## Before dispatch

Use `implement-spec --strategy threaded SPEC` with the approved change.
Follow [Plan-first execution](../milestone-plans.md) and
[Bookkeeping](../bookkeeping.md). For adopted work use the primary
milestone checkpoint and preserve its exits. This prototype supports a
single coordinator on a clean branch of the selected project Git board. Personal and external
trackers, partial selectors, nonlocal dependencies, closeouts and existing
owners need separate reconciliation. Keep those assignments on their
original tracker. Local exclusion cannot coordinate independent clones.

Confirm approval for paid worker sessions, local commits and the exact T3
project, provider, sandbox and access settings. Stop if these cannot be
established. T3 must already serve this project and support `thread start`
with `--worktree`, `--branch`, `--json` and `thread show --json`. Reuse project
defaults only when authorized. An optional exact `worker` route in the selected
routing file uses Codex or Claude. Observed configuration does not establish
actual model serving. Never enable services or change access for this recipe.

Use the installed implementation scripts as `S`, the absolute checkout as
`ROOT`, and a private directory outside the checkout as `RUN`. Save the
selection once. On resume reuse it unchanged.

```sh
python3 "$S/execution_strategy.py" resolve --strategy threaded --json > "$RUN/selection.json"
python3 "$S/workflow_preflight.py" --repo-root "$ROOT" --selection "$RUN/selection.json" --json
```

Write `$RUN/order.json` from the approved spec path, full base SHA, exact
authorized change and live card IDs. List only individually owned files and
required checks. For adopted cards also supply `"milestone":"ID"` and
`"accepted":["PRIOR-ID"]` based on evidence. Keep independent work inside the
authorized group. Reconcile spec drift before proceeding.

```json
{
  "spec": "docs/export.md",
  "base": "REPLACE_WITH_FULL_COMMIT",
  "change": "Include a header in the export.",
  "cards": {
    "APP-0001": {"paths": ["src/export.py"], "checks": ["header"]}
  }
}
```

## Coordinator loop

```sh
python3 "$S/threaded.py" --repo-root "$ROOT" plan --order "$RUN/order.json"
# Only with explicit session authority, select one eligible card.
python3 "$S/threaded.py" --repo-root "$ROOT" dispatch --order "$RUN/order.json" --selection "$RUN/selection.json" --card APP-0001 --launch-t3
python3 "$S/threaded.py" --repo-root "$ROOT" collect --card APP-0001
```

- `plan` reads the scoped queue. Never promote Backlog or take another
  owner's claim. `dispatch` journals intent, claims through the board and
  starts one independent thread. Wait for completion before collecting.
  A running thread remains bound across coordinator restarts.
- `collect` reads the same thread and run. A settled ordinary missing input
  or tool moves the card to Blocked. Preserve its worktree. Plan again for
  unrelated eligible work. A safety restriction latches a repository-wide
  human review hold (`safety-review`). A failed host run also stops dispatch
  (`host-review`). Never assume a host error is an ordinary blocker.
- For ready work the coordinator records a local candidate commit in the
  worker worktree. Inspect the diff from `base` to `candidate`. Independently
  run required checks there, verify scope and reconcile remaining obligations.
  A worker message cannot approve its own work. On failure preserve the exact
  candidate and stop for reconciliation. Keep external and human gates intact.
- Write the normal board acceptance file with one record per named check,
  each on the exact candidate. Use `human-pending` only when the candidate
  may be integrated but required human acceptance remains open. Run
  `python3 "$S/threaded.py" --repo-root "$ROOT" integrate --card APP-0001 --acceptance "$RUN/acceptance.json"`.
  This rechecks the thread, checkout and evidence, fast-forwards locally
  and calls guarded finish. Replan the remaining work. Card results alone
  never close the group or RFC.

Private receipts live in the Git common directory under
`implement-rfc-threaded/ID.json`. Preserve them and the worktrees. For an
interruption, inspect the receipt, board, refs and T3 thread by its recorded
ID or unique dispatch title. Never repeat a launch or blind commit after
lost output. A pending claim, launch, recording, integration or stale lock
requires manual reconciliation of actual effects before continuing. This
prototype has no automatic retries, cleanup or reassignment.
