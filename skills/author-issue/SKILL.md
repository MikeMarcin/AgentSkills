---
name: author-issue
description: Draft one checkable issue or file a saved card on the selected tracker, including recovery after a lost reply.
---

# Author one issue

Describe one outcome, its scope and an observable check. Include the source
of the finding when useful. For an open design choice, put the alternatives,
reason and source path in the scope and the deciding experiment in the
check. Keep suggestions distinct from requirements. Split independent
outcomes. Epic and initiative labels describe grouping. Leave ownership
to claim time.

Set `SKILL_DIR` to this installed skill and `DRAFT` to a new absolute path
outside the skill and live board. Keep personal drafts outside the product
checkout. For a bug, capture the symptom and how to replay it.

```sh
python3 "$SKILL_DIR/scripts/draft.py" "$DRAFT" --title "Fix Settings help" \
  --scope "Settings > Help opens a missing page" \
  --check "Open Settings > Help and verify the Settings guide appears"
```

Optional flags are `--origin`, `--epic` and `--initiative`. If the issue serves
a spec, add `--spec docs/export.md#EXP-1,EXP-3` with the checks it delivers, or
only the path for related work. Repeat it for another spec. Return the saved
path and `filing_id`. A draft needs no tracker, parent RFC or spec.

An issue never holds a new or changed promise. Draft that with `author-spec`,
or name it as missing.

Only for requested filing, find the installed `implement-rfc` package by name and
follow **Individual filing** in its `references/bookkeeping.md` on the selected
writer. Open that file directly. The package's SKILL.md is for RFC work.
On timeout reuse the original bytes and UUID, even if a title matches another
card. If the writer or companion is unavailable, or an older one refuses the
spec link, keep the draft unchanged and report what it can't do. Never drop the
link to get it filed. Filing grants no claim or implementation authority.
