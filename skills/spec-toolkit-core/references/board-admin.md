# Board administration (Rejected RFCs and ID counters)

Read only when recording a Rejected RFC or administering ID counters,
reservations and rewind overrides. Ordinary board operations are in
[Board commands and contracts](bookkeeping.md).

## Rejected RFCs

`Rejected` is a terminal RFC status, distinct from Deferred (a Deferred RFC may
return; a Rejected RFC never does). Record it only on an explicit owner
decision. A Rejected RFC cannot be scheduled, scoped or imported into a
milestone plan, named by a non-terminal card, or reactivated by amendment or
status flip (reconsidering requires a new RFC from scratch).

Each card still open when its RFC is rejected closes into `Done` with
`metadata: {"resolution": "rejected"}` and the owner's quote (in body or
`metadata.owner_quote`). `resolution: "rejected"` is valid only in `Done` on a
card linked to a Rejected RFC. Cards delivered before the rejection stay plain
`Done`: their work landed, and other cards may depend on it. Validation cannot
tell a forgotten marker from delivered work, so mark every card the rejection
closes when recording it. Non-rejected cards may not depend on rejected cards;
`queue` reports them as `rejected`; closeout, done-counting and delivered-scope
accounting exclude them. `terminal_rfc_status` (normally `Auto-Verified`)
remains the delivered terminal status. Enforced by `issue_board.py validate`,
`audit_board.py` and `milestone_plan.py`.

## Counters, reservations and history

`next_id.mode` is `single-file` or `per-area` (filenames `AREA`, values
`AREA-NNNN`). Validation and allocation share the same high-water model across
live IDs, reservations and Git history on branches, remotes, tags and `HEAD`
(excluding transient checkpoint refs). The default 2,000-commit history bound
refuses if exceeded rather than ignoring unseen history (raise
`allocation.history_limit` explicitly when justified). Fetch the integrator's
known refs before cross-machine allocation; shallow history cannot see remote
allocations.

A per-area category with no remaining cards/reservations needs no counter file
and resumes at its historical high water if allocated again. Single-file boards
always require their counter, and present counters cannot rewind. Deliberate
overrides live under `allocation.rewind_overrides` as
`{area, floor, waived_through, date, reason}` (never waives live/reserved IDs
or later high-water values). Reserve on `main`, commit counter + receipt files,
then hand IDs to lanes.
