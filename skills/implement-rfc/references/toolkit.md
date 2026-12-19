# Optional specification toolkit

Select individual packages for the smallest installation. Add the matching
canonical workflow when choosing a forwarding name. The flat
`agentskills/spec-toolkit` MASK bundle selects author-issue, author-rfc,
author-spec, implement-rfc, implement-spec, attended-review, agent-docs and
improvement. Keep the project's existing implement-rfc settings. No new
provider, automatic filing, host, service startup or account is selected.

Use `mask capabilities --json`, inspect `list` and `status` for the intended
checkout, then `mask bundle show agentskills/spec-toolkit --json`. Preview
`mask bundle install agentskills/spec-toolkit --project ROOT --dry-run --json`.
Check the exact skills, setup effects and project paths. Only on an authorized
install replace `--dry-run` with `--approve-plan HASH` using that preview.
Preserve collisions. To reverse, preview and approve `bundle uninstall` for
the same bundle and project. Verify separately selected tools, configuration,
authored plans, claims and pending reviews survive. Keep private records
outside the installation.

## Preview an adapter

Adapters are disabled unless named in a separate trusted private policy.
Reference only files authorized for this project and reader. Keep service
addresses, access settings and identities in the owning tools. Supply their
exported records locally. The preset never contacts an endpoint. Example

```json
{"schema":"spec-toolkit.v1","project":"demo","actions":{
  "guidance":{"versions":[1,1],"input":"/private/example/.agent-docs.json"},
  "review":{"versions":[1,1],"input":"/private/example/returned.json"}
}}
```

Run `python3 scripts/toolkit.py --repo-root ROOT --skills DISCOVERY_DIR
--policy POLICY` from implement-rfc. Use the active skill directory, such as
the consumer's .agents/skills. Inventory reports each adapter separately.
Require `--action NAME` before using that connection. Exit 2 holds the
selected action if disabled, unavailable, incompatible or misrouted.
The two version numbers are the allowed inclusive reader majors. Current
readers accept only their exact v1 format. Use `--help` for the action names.

Compare the returned digest with the input immediately before using the
reported producer command. Check current project, origin, routing, exact
revision, permissions and applicability with that tool. The preview confirms
reader presence and format only. It never authorizes a write or establishes
a verdict, claim, delivery, landing or completion. Preserve native history
and pending records when disabling an action. Remove just that policy entry.
