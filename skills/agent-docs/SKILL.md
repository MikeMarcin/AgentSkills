---
name: agent-docs
description: Scaffold local guidance, select instructions and standing specs for a path and task, and check their links, scope and source anchors.
---

# AgentDocs

Use the standard library CLI with an explicit checkout root. For an offline
standalone installation place only `scripts/agent_docs.py` in a new local tools
directory and run it with Python 3.11+. MASK can also select this package.
Neither route needs a service or project-specific profile.

Preview with `python3 scripts/agent_docs.py --root ROOT scaffold`. Inspect the
paths and conflicts and add `--apply` only when scaffold creation is authorized.
Keep the reported digests for rollback. Remove only unchanged created files.
Existing instructions remain authoritative. Keep repository policy in the
checkout. A scaffold is a starting point, never evidence of host loading.

Run `python3 scripts/agent_docs.py --root ROOT context lib/parser.py --task test`
for the working tree. Supply `--rev COMMIT` for a Git tree. Use `validate` with
the same arguments for a focused check. Both report unresolved context and
return 2 on findings. Direct reads ignore caches. Read the reported sections
in order. Resolve conflicts with both sources before acting.

The root and applicable ancestor AGENTS.md files apply automatically.
Use `## Task: test` for a task-specific section ending at the next second-level
heading. A line such as `Rule output = json` declares a constraint that can be
checked for disagreement. Compare other prose yourself. Plain inline local
Markdown links, simple heading fragments and line anchors are checked. Commands
and external links are never run. A changed digest calls for review.

Register additional sources in .agent-docs.json. The optional budget counts
characters. Scope is a relative directory or file. Omit tasks for all tasks.
Unclassified entries need review. Historical and superseded entries stay out.

```json
{"schema":"agent-docs.v1","budget":12000,"sources":[
  {"path":"docs/parser.md","scope":"lib","tasks":["test"],"status":"current",
   "kind":"contract","anchors":[{"path":"lib/parser.py","text":"def parse("}]}
]}
```

A source or anchor can include its reviewed SHA-256 in `sha256`. Keep extra
build and inventory validation in the project's own profile and run those
checks separately. No project-specific adapter is installed by default.

## Review a standing contract

Describe effective behavior in ordinary Markdown registered as a current
contract. Compare `git diff TARGET...HEAD -- CODE TESTS SPEC ADR` and any
working changes. Review the old and new wording using the same path and task
with `--rev TARGET` and `--rev HEAD`. The branch proposes behavior for the
target until integrated. Keep the rationale and rejected choices in a linked
ADR. Leave the original RFC at its historical revision. If behavior is
unchanged, record why the refactor needs no contract change in the review.

## Optional Curator

Supply `scripts/curator.py` alongside core only for evidence work. Run
`python3 scripts/curator.py --root ROOT` with a project-owned .curator.json.
No scaffold or live tracker is needed. Treat exports as private. Example policy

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

An input can specify `"reader":"handback","candidate":"NAME"` for an exported
producer snapshot. Set disputed to true on conflicting changes. Use
`--propose` to see the diff, provenance, affected scope and configured incoming
references. Inspect the sources and check completeness of the reference list.
Only apply a single reviewed proposal with `--apply-reviewed SAVED_JSON`.
Review and commit the ordinary diff and retain the policy and evidence.
Do not classify by age or infer that optional support is enabled.

For explicitly requested synthetic history qualification only, follow the
[Curator history rehearsal](history.md). Keep local evidence loose until
independent verification, grace and a separate review.
