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
