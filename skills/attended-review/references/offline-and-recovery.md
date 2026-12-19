# Offline intake, storage and crash recovery

## Decision intake and offline fallback

The live UI POSTs decisions and feedback immediately. Offline HTML
(`html --output FILE`) saves progress in browser localStorage only as a
convenience until the driver runs `import --file FILE` (`-` reads stdin). Both
use version-2 intake (v1 omits `feedback`/`diagnostics`):

```json
{
  "schema_version": 2,
  "session": "SESSION_ID_FROM_STATUS",
  "decisions": [
    {"candidate": "APP-0042-layout", "fingerprint": "FINGERPRINT_FROM_STATUS",
     "decision_id": "unique-id", "outcome": "accept", "note": "Optional note"}
  ],
  "feedback": [
    {"candidate": "death-C", "fingerprint": "FINGERPRINT_FROM_STATUS",
     "feedback_id": "unique-id", "note": "Reject for death; consider for pain",
     "attachments": [], "expected_feedback_id": null}
  ],
  "diagnostics": []
}
```

- **Outcomes**: `accept`, `reject`, `select` (requires nonempty unique
  `selected` array from candidate options; option groups allow `select` or
  `reject`), or `withdrawn` (clears only the answer, keeping feedback). Skips
  and pauses produce no verdict.
- **Idempotency & revisions**: Repeating the same `decision_id`/`feedback_id`
  with identical content is a no-op; reusing an ID with different content
  refuses. A new ID revises the verdict/feedback and preserves prior values in
  history. Editing feedback on an answered item keeps its outcome; reuse
  suggestions never approve another use.
- **Atomic validation & bounds**: Intake validates session ID, fingerprint and
  prepared/protected state as one atomic set — any stale or malformed entry
  saves none of the set (an old offline export may refuse after material
  changes; inspect what was reviewed instead of claiming acceptance). Optional
  `expected_feedback_id` enforces optimistic concurrency (offline exports omit
  it for deliberate reconciliation). Max 4 attachments per answer/feedback, 4
  MiB per image data URL (3 MiB UI source limit), 20 MiB total intake;
  `diagnostics` records playback errors only (≤2000 chars, no verdict).

## Session storage and Hand Back archive

New sessions use `session.sqlite3` (rollback journal); legacy `session.json`
without a database stays on the JSON runtime. Each SQLite Hand Back atomically
exports readable UTF-8 `session.json` through that Hand Back marker (containing
decisions, notes, versions, attachments and events) for inspection, search or
read-only older readers. Interrupted exports replay automatically on repeat
`hand-back`, `serve` or `wait`. Back up SQLite via SQLite's backup API to a
separate destination.

## Local host security and crash recovery

The legacy server binds `127.0.0.1` only, checks Host/Origin and bearer token
(passed in the URL fragment), enforces CSP (no remote content/framing) and
never runs Git or shell commands. Keep URLs and tokens private.

Lock and preparation recovery (crash steps only, not routine checkpoints):
- Resource claims are persisted before readiness and cleared only after
  invalidation, leaving conservative protection on crash. Commands report busy
  locks rather than guessing a writer is dead.
- After an abrupt kill, verify no controller/prepare process is using the lock
  before removing only its empty `.lock` directory; release conservatively held
  claims via `resume-development --candidate ID` from the owning checkout
  (never delete the shared registry).
- If a preparation controller was killed abruptly, verify and stop its specific
  command tree through the native process adapter, then record
  `resume-development --candidate ID --preparation-stopped` (never use it as a
  shortcut while a live controller is running).

For a protected standalone decision packet, use the optional
[private local inbox](private-inbox.md) to deduplicate requests and retain
searchable immutable Hand Back snapshots alongside the producer archive.
