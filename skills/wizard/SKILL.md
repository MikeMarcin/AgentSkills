---
name: wizard
description: Guide a person through required manual steps one at a time with resumable local HTML or CLI progress.
---

# Wizard

Automate what you can observe. Define one action and expected result per step:
`observation` for agent measurements, and `ack`, `choice` or `text` for actual
human responses. Credentials go directly into the destination app — keep
secrets out of wizard definitions, state, exports and evidence.

Use Python 3.11+ with the installed `scripts/wizard.py` (`py -3` on Windows).
Commands emit JSON; pass the same `--state DIR` every time (ignored checkout
path such as `.mask/sessions/wizard/NAME`, or external runtime state with
`--source-root SOURCE` for personal workflows).

- **Author a new wizard** — Read [authoring](references/authoring.md) for the
  definition JSON schema, response formats and limits, then run
  `init --definition FILE --state DIR` (idempotent for identical definitions;
  changed definitions require a new state directory).
- **Run live** — Run `serve --state DIR --open` and keep the private loopback
  host running (another driver can attach; `stop --state DIR` stops only this
  host). Read `status --state DIR [--since REV]` for the next step. Record
  measured evidence with `record --state DIR --step ID --actor agent --value-file FILE`
  (or `--value JSON`). Use `--actor human` only to transcribe an actual human
  response — never infer human answers.
- **Pause, resume & offline intake** — `pause --state DIR` preserves every
  answer; `resume --state DIR` continues at the first pending step.
  **Always run `resume` before `import` on a paused wizard** (`import` refuses
  paused state). For standalone offline HTML (`html --output FILE` /
  `import --file FILE`, `-` for stdin), external `--source-root` rules or
  `attended-review` handoff, read
  [offline and handoff](references/offline-and-handoff.md).

Continue the original task once prerequisites complete. Candidate protection
and human acceptance verdicts remain with `attended-review` and `implement-rfc`.
