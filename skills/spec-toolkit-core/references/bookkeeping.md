# Board commands and contracts

Run `python3 <asset-root>/scripts/issue_board.py --repo-root ROOT COMMAND`.
All commands accept `--json` and return a versioned compact object. On nonzero
exit, parse the returned JSON instead of re-reading the whole board.

| Command | Purpose |
|---|---|
| `queue --rfc RFC-ID [--rfc RFC-ID]` | Scoped active work and next eligible card |
| `queue --area AREA` | Explicit monorepo area scope |
| `queue --human-waiting` | Cards parked for human attendance |
| `queue --all --history` | Intentional complete inventory |
| `inspect ID [--body]` | Selected metadata, dependencies and optional Markdown |
| `validate [--rfc RFC-ID / --include ID ...]` | Global identity/counters and scoped workflow; no scope checks all |
| `allocate [--area AREA] --count N --reserve-for TOKEN` | Main-integrator reservation and counter advance |
| `move ID --to LANE [--parked-on TOKEN / --blocked-by TOKEN]` | Guarded move/link repair without commit |
| `claim ID [--platform PLATFORM]` | Commit eligible Ready card into In Progress |
| `finish ID --acceptance FILE --paths FILE ...` | Commit approved acceptance and supplied paths |

Mutations support `--dry-run`; `claim`/`finish` support `--expect-revision SHA`.
`queue` prefers a sole eligible in-progress claim, then ordered-index RFC order
(when configured), then priority (default P2) and stable ID. It reports
ambiguity and external handoffs without auto-promoting Backlog.

## Canonical frontmatter and lanes

Cards use one field per line between `---` fences (JSON values or plain strings;
arrays/objects must be JSON; no multiline YAML or implicit dates):

```yaml
---
schema: implement-rfc.card.v1
id: APP-0001
title: Add selected behavior
status: Ready
rfcs: ["RFC-APP-0001", "RFC-LIB-0002"]
depends_on: []
priority: P1
platforms: ["mac", "win"]
metadata: {"estimate":3}
---
```

Required fields: `schema`, `id`, `title`, `status`, `rfcs`, `depends_on` (empty
`[]` for independent work). Optional fields (`closeout_for`,
`external_depends_on`, `priority`, `platforms`, `parked_on`, `blocked_by`,
`acceptance`, unrestricted `metadata`) are defined in
`schemas/issue-card.schema.json`. Lanes: `Inbox`, `Backlog`, `Ready` (local
dependencies Done), `In Progress`, `Parked` (requires reason token, e.g.
`human-review`), `Blocked` (requires blocker token), `Done` (terminal — create
follow-up cards for new work; never rewrite historical acceptance).

For **Rejected RFCs** or **ID counters, reservations and history overrides**,
read [Board administration](board-admin.md).

## Acceptance and explicit Git authority

`finish --acceptance FILE` shape:

```json
{"approved":true,"decision":"done","records":[
  {"criterion":"AC1","outcome":"pass","revision":"actual source revision",
   "evidence":{"kind":"observation","detail":"What was exercised and observed"}}
]}
```

`decision` is `done` (requires passing records) or `human-pending` (stores
partial evidence, parks on `human-review`, does not close RFC). Evidence kinds:
`command`, `observation`, `artifact`, `freeform`. For a card with `metadata.specs`,
`done` is refused while a change to the linked spec since the claim is unsettled. Follow
[When the spec changes during work](specs.md#when-the-spec-changes-during-work) and add the
`"specs_reviewed"` value it gives you. `record_evidence.py
--repo-root ROOT --criterion AC1 [--output NEW_FILE] -- COMMAND ARG ...`
captures revision, exit code, elapsed time and output tails without a shell
(exit 0 proves command success, not semantic acceptance).

`claim`/`finish` require an empty Git index, preserve unrelated working files,
never push, and take individual repo-relative paths (not folders/globs). Card
moves and pristine repaired Markdown links within `bookkeeping.link_roots` are
staged automatically; already-dirty bookkeeping files need explicit inclusion or
a prior commit. Symlinks, protected link edits, collisions and stale reads
refuse; inspect Git status on failure without resetting unrelated work.

## Individual filing

Resolve the selected roots first. For project or personal Git, the main integrator
runs `python3 scripts/file_issue.py --repo-root ROOT DRAFT [--area AREA]` on a
saved author-issue draft. It keeps the draft's spec links and lists missing or repeated
checks as `spec_problems`. Keep private drafts outside product trees. Check the
reported mode, roots, ID and digest. With filing authority repeat with `--apply`.
At `commit-reservation`, review and commit just the reported counter and receipt
in the selected workflow repository. Repeat with `--apply` to write the
Backlog card. At `commit-card`, inspect and commit just the reported path.
The helper never commits. On a lost reply, preview the same unchanged draft.
`reserved` means the reservation is committed but the card is missing.
`existing` identifies the mapped card even after lane changes. Verify its
commit before reporting completion. Reconcile conflicts and uncommitted
files first. Never issue a new UUID on timeout. The reservation maps
one immutable filing to one native ID within this board. No third-party exporter
or cross-machine exclusion is implied.

Run `python3 scripts/tracker_capabilities.py --repo-root ROOT` with the same
mode and workflow root as the board. Paths are private. Search uses local Git
files. Import means the existing staged procedure with typed plan adoption.
Keep its original source, private mapping and unresolved external handoffs in
the tracker. An external link alone proves no upstream completion. Check the
actual upstream commit and the consumer's local handoff. There is no generic
provider exporter. Refuse restricted or lossy transfer. Use
`--require exclusive-claim` to refuse automation needing global exclusion.
Unknown permission requires the existing operation's guard. After an interrupted
batch compare each reservation, mapped path and live plan before resuming
missing steps. Never substitute a new issue for an uncertain response.

For explicitly isolated two-worktree exercises only, see the
[local coordination pilot](local-coordination.md). It never replaces a Git writer on failure.
