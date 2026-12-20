# Local session

Use the explicit absolute consumer root. For each selected skill, the consumer
places this shape in `.mask/skill-config/<skill-name>/project.json` and
prepares a private scratch directory directly under that root. Use matching
opaque values in both profiles when passing a receipt between them.

```json
{
  "project": "demo", "principal": "editor", "audience": "team",
  "revision": "v1", "scratch": "work", "adapter": "listing",
  "contract": "animation-exchange/1.0",
  "schema_sha256": "fbdd893767527070665871577b9ea25e6fbaee13bb045e59186e5780e4be92d8"
}
```

With Python 3.11+ and the installed package’s `scripts` on the import path,
call `profile(root)` from the skill’s Python module (replace hyphens with
underscores). Use the returned scratch directory only within that invocation.
If the context is missing or conflicts with the request, obtain the correct
profile from the consumer. Never infer a project from a shared installation.

The adapter ID selects consumer-supplied code through an explicit registry.
Keep paths, credentials, names, live grants and resolvers local. Use opaque
identifiers in shared records. The consumer sets retention, processing locations,
allowed uses, expiry, proof tier, comparison tolerances and decision owner.

## Exchange 1.0

Install `jsonschema>=4.18,<5` and `rfc3339-validator>=0.1.4,<1` with the
consumer’s Python environment. The module’s `exchange.validate(record)` checks
one closed [record](schema.json). Use `decode(raw_bytes)` at the input boundary
and `exchange.bind(query, results, checkout)` to join a selection. The
[four examples](examples.json) exercise shape only. Their placeholders and
dates confer no authority. Check the managed package revision and the exact
schema digest above before adoption. Preserve the prior binding on mismatch.

A take revision fixes the source artifact, track, rig, half-open sample range
and rational seconds per sample. Sample zero starts at zero. At 24 Hz, sample
24 is at one second. Retain irregular source timestamps with a versioned
resampling rule. Store consumer extensions separately against the record hash.
