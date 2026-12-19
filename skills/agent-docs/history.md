# Curator history rehearsal

Use only on synthetic inputs in a disposable POSIX Git repository with Git LFS
and a local bare origin. Separate repositories and private caches enforce
different audiences. A catalog filter cannot enforce storage permissions.
Core AgentDocs needs none of these files. This rehearsal leaves prior Git
history intact. It does not authorize production retention changes.

## Seal

Measure loose bytes first. Put the following line in the fixture's .gitattributes
and run Git LFS setup locally in that fixture.

```text
.history/volumes/*.zip filter=lfs diff=lfs merge=lfs -text
```

Prepare an external JSON file like this, replacing example identities with
the committed revision and actual file digest. Review eligibility manually.
Keep current instructions, secrets, active work, unresolved dependencies and
pending reviews out. Each historical version needs an immutable ID.

```json
{"schema":"curator.seal.v1","generation":1,"max_bytes":1048576,"records":[
 {"id":"record:demo/parser@1","project":"demo","access":"team","period":"2026-12",
 "path":"results/parser.txt","revision":"FULL_COMMIT","sha256":"FILE_DIGEST",
 "conditions":"release fixture","links":[],"supersession":null,
 "status":"historical","approved":true,"pending":false,"resolved":true,"sensitive":false}]}
```

Run `python3 scripts/history.py --root ROOT seal POLICY`. Inspect the catalog
and LFS pointers. Publish only to the fixture's local origin. Commit the
catalog and volumes before changing any originals. Retain earlier catalog
generations. Repack by changing generation and volume limits, retaining
record metadata. For rollback restore the prior catalog and review links.
Rehearse with the original source present. Caps apply to loose members.
Oversize records need a separate decision.

## Read intentionally

Use a second clean clone with `git -c lfs.fetchexclude='.history/volumes/**'
clone --no-local ORIGIN READER`. Run the following search without a budget for
its cost and coverage, then explicitly add `--bytes MAX --cache PRIVATE_DIR`
to fetch and verify. Keep the cache outside all checkout roots. The search
returns exit 2 for incomplete coverage. Missing payloads are never negative
evidence. Use `--key record:demo/parser@1`, omit the version for all versions,
or use `--path ORIGINAL --revision COMMIT` to restrict routing.

```sh
python3 scripts/history.py --root READER search --project demo --access team --query parser
```

## Verify before a removal proposal

Create an external plan with project, access, budget in bytes, records (array
of exact versioned IDs), approved, pending, resolved, reviewed_at (Unix seconds)
and a positive grace_seconds. This file is the rehearsal owner's reviewed
policy. Keep verification evidence private and separate from the checkout.

```sh
python3 scripts/retirement.py preview --root ROOT --plan PLAN --cache CACHE
python3 scripts/retirement.py verify --root READER --plan PLAN --cache READER_CACHE --output EMPTY_DIR --proof PROOF
python3 scripts/retirement.py patch --root ROOT --plan PLAN --cache CACHE --proof PROOF --output NEW_PATCH
python3 scripts/retirement.py restore --root READER --plan PLAN --cache READER_CACHE --output RESTORE_DIR
```

After grace, review the generated patch separately. It changes no checkout
itself. Check all inbound references and current obligations again. The
built-in scan covers tracked prose and JSON by filename. Review other formats
and aliases separately. Match the independent restore and catalog before
considering any removal. Use an empty restore directory first. A later edit
at an original destination refuses restore. No automatic removal is provided.
