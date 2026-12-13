---
name: wizard
description: Guide a person through required manual steps one at a time with resumable local HTML or CLI progress.
---

# Wizard

Automate what you can observe. Use the [interface](references/interface.md)
to define one action and expected result per step. Choose `observation` for
agent measurements and `ack`, `choice` or `text` for actual human responses.
Credentials go directly into the destination app. Keep secrets out of wizard
content, storage and evidence.

Use Python 3.11+ with the installed `scripts/wizard.py`. Supply the same
`--state DIR` each time. Use ignored checkout state such as
`.mask/sessions/wizard/NAME` or, for personal workflows, external runtime
state and `--source-root SOURCE` on every command.

- Start with `init --definition FILE`. For a guided session run `serve --open`
  and keep the private loopback host running. Another driver can attach.
- Read `status` for the next step. Record evidence with
  `record --step ID --actor agent --value-file FILE`. Never infer human answers.
- Retain partial progress across `pause` and `resume`. Use `stop` for this host.
  Alternatives are `cli` or `html --output FILE` and `import --file RESPONSES`
  for partial offline replies.

Continue the original task when prerequisites are met. Candidate protection
and human acceptance remain with `attended-review` and `implement-rfc`.
