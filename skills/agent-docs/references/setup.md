# Set up guidance

Run `python3 "$SKILL_DIR/scripts/agent_docs.py" --root "$ROOT" scaffold`.
Review the proposed paths and conflicts. Add `--apply` only for authorized
creation. Keep the reported digests for rollback. Remove only unchanged
created files.
Existing instructions remain authoritative. Keep repository policy in the
checkout. A scaffold is a starting point, never evidence of host loading.

Register additional sources in `.agent-docs.json`. The optional budget counts
characters of guidance selected for display. Exceeding it reports unresolved
context while checks continue. Scope is a relative directory or file. Omit
tasks for all tasks.
Unclassified entries need review. Historical and superseded entries stay out of task context.

```json
{"schema":"agent-docs.v1","budget":12000,"sources":[
  {"path":"docs/parser.md","scope":"lib","tasks":["test"],"status":"current",
   "kind":"contract","anchors":[{"path":"lib/parser.py","text":"def parse("}]}
]}
```

Use `"kind":"contract"` for a standing spec. Run `specs` to check that a
current contract appears and `specs --show docs/parser.md` to check its links
and source anchors. A contract may link an RFC, issue or ADR directly.
It needs no parent document. To register the same path in more than one
scope, make sure the path and task filters can identify a single entry.

For a long guide add `"context": false` to its contract entry. It stays
searchable and `specs --show` checks its evidence. It contributes no rules,
links or text to `context` or path-based `validate`. Omit this option for
required guidance. Check the installed version before adopting this option.
Older readers ignore it and still include the full guide.

A source or anchor can include its reviewed SHA-256 in `sha256`. Keep extra
build and inventory validation in the project's own profile and run those
checks separately. No project-specific adapter is installed by default.
