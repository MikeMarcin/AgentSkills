# Stage one selection

For each selected take complete the private custody sheet. Keep an opaque
evidence reference in each grant and the details in the consumer’s store.

| Field | Record |
|---|---|
| Source | Provider, sanitized citation, pack and item revisions, retrieval time and method, original format, track, range, timebase, rig, length and SHA-256 |
| Terms | Snapshot digest and revision, reviewer and date, credit, restrictions, exceptions, withdrawal contact and expiry |
| Capture | Performer and recording-owner release references, purposes, processing locations, audience, retention and deletion rules |
| Uses | Allow, deny or unknown for listing, preview, read, storage, edits, raw and edited sharing, third-party transfer, history, embedded delivery, resale and training |
| Derivatives | Separate identity, parents, grant evidence and storage for extracts, solves, controls, exports and previews |

Use the consumer’s trusted `resolve(session, take, use)` for the exact take
revision, source digest, project, principal and audience. It must return the
single current [grant](examples.json) for that use. Treat missing consent,
unmet attribution, conflicting evidence, inherited restrictions, expired terms
or withdrawal as denial. The helper checks the returned facts. It cannot
establish whether a release is genuine.

After an authorized selection, continue the [search example](search.md).

```python
from acquire_animation.stage import stage

receipt, key = stage(session, query, results, selection, take_id, revision,
                     providers=providers, visible=visible, resolve=resolve,
                     read_original=read_original)
```

Only the operator’s read adapter may resolve that take to original bytes.
Never use a preview, execute a scene driver or treat a URL as permission.
The helper rechecks the listing and all requested grants plus list, read and
store. It installs a new private `<key>.source` file only after matching
length and digest. Keep the returned receipt and key in the consumer’s
immutable index. Any exported checkout stays pending.

A refusal removes any file that this call added to scratch and keeps an
earlier `<key>.source`. The exception is `cleanup-failed`: the disk refused the
removal, so original bytes may remain. Stop staging and have the operator remove
temporary files and any `<key>.source` whose key is not in the index.

On `Refusal` return the fixed reason, never a resolver traceback. Before
disclosure, report only a redacted diagnostic. For a visible take the curator
may call `stage.blocked(query, results, take, refusal_grant)` to issue a
blocked checkout with refusal evidence and no staged field.
For an unavailable listing request a bounded manifest from the operator.
If cleared input exists elsewhere, start a new search for that source.
