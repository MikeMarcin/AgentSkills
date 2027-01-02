---
name: author-issue
description: Draft one checkable issue or file a saved card on the selected tracker, including recovery after a lost reply.
---

# Author one issue

Load the `spec-toolkit-core` skill. `TOOLS` is its folder. If it isn't installed, say so, give
`mask bundle install agentskills/spec-toolkit` and change nothing.

Describe one outcome, its scope and an observable check. Include the source
of the finding when useful. For an open design choice, put the alternatives,
reason and source path in the scope and the deciding experiment in the
check. Keep suggestions distinct from requirements. Split independent
outcomes. Epic and initiative labels describe grouping. Leave ownership
to claim time.

Set `DRAFT` to a new absolute path outside the skills and the live board. Keep
personal drafts outside the product checkout. For a bug, capture the symptom
and how to replay it.

```sh
python3 "$TOOLS/scripts/draft_issue.py" "$DRAFT" --title "Fix Settings help" \
  --scope "Settings > Help opens a missing page" \
  --check "Open Settings > Help and verify the Settings guide appears"
```

**For an RFC,** save the card next to it as `issues/DRAFT-0002-<slug>.md` and add `--rfc RFC-DRAFT-0001 --id DRAFT-0002`, with `--after DRAFT-0001`
for an issue that has to be finished first. Carry over what the RFC says about this piece: limits, the existing code to use or extend, and any
comparison that is still open with the test that decides it. Whoever builds the issue may see nothing else. It is imported with its RFC, so don't file it.

Other optional flags are `--origin`, `--epic` and `--initiative`. If the issue serves
a spec, add `--spec docs/export.md#EXP-1,EXP-3` with the checks it delivers, or
only the path for related work. Repeat it for another spec. Return the saved
path and, for an issue that stands alone, its `filing_id`. A draft needs no tracker, parent RFC or spec.

An issue never holds a new or changed promise. Draft that with `author-spec`,
or name it as missing.

Only for requested filing, follow **Individual filing** in
`TOOLS/references/bookkeeping.md` on the selected writer. On timeout reuse the
original bytes and UUID, even if a title matches another card. If the writer
is unavailable or can't store the spec link, keep the draft unchanged and report
what is missing. Never drop the link to get it filed. Filing grants no claim or
implementation authority.
