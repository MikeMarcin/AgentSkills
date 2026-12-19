# Review a proposed guidance correction

Run the installed `scripts/curator.py` alongside `agent_docs.py` with
`--root ROOT` to inventory the inputs in the project's `.curator.json`.
No scaffold or live tracker is needed. Keep the exported records private.

```json
{"schema":"agent-docs.curator.v1","inputs":[
 {"id":"note@1","path":"past.md","scope":"desktop","status":"historical",
  "conditions":"no plugin","retest":"plugin introduced"},
 {"id":"support@2","path":"contract.md","scope":"desktop","status":"current"}],
 "link_sources":["README.md"],"changes":[
 {"old":"note@1","new":"support@2","guide":"guide.md","before":"Unavailable.",
 "after":"Optional on desktop.","scope":"desktop","reason":"Plugin introduced",
 "revision":"v2","impact":"setup instructions","conditions":"requires plugin"}]}
```

To read a frozen producer export, set `"reader":"handback"` and
`"candidate":"NAME"` on its input. Check the exact decision and scope.
Mark conflicting changes with `"disputed":true`. Age alone says nothing
about applicability. Optional support may still be disabled.

Run with `--propose` and save the JSON output separately from the policy.
Check the diff, scope, provenance and incoming references. Inspect the
sources and check for references missing from `link_sources`. A
`resolve-conflict` result needs reconciliation before applying anything.

Only for an authorized edit, pass `--apply-reviewed SAVED_JSON` with a
single reviewed proposal. If inputs changed, regenerate and review the
proposal. Check the resulting guide diff. Retain the policy and evidence
and commit only within the project's instructions.
