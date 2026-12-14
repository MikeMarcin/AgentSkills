# Portable skills in MASK

Use `skills/<id>/SKILL.md`. Match the lowercase directory ID in `name`. Keep
`description` on one plain or quoted line (multi-line YAML block scalars like
`>` or `|` fail validation). Quote values containing `: ` or ` #`. Optional
fields include `license`, `compatibility`, flat `metadata` and
`disable-model-invocation`. Keep regular files inside the package. Host hooks,
tool grants, plugins, dynamic shell preprocessing and generated native roles
belong outside it.

- **Automatic discovery** is the default. Describe the task precisely.
- **Manual invocation** uses `disable-model-invocation: true` for Claude and
  Gemini/Antigravity, plus `agents/openai.yaml` with:
  ```yaml
  policy:
    allow_implicit_invocation: false
  ```
  for Codex. Strip model-trigger lists from a manual-only skill's `description`.
  Preserve existing invocation policy unless asked to change it.
- **Deployment scope** determines who sees a skill. Put consumer facts in
  `.mask/skill-config/<id>/`. Resolve helpers from the installed skill and
  project paths from the consumer root.

Create a separate skill when users invoke it independently or another skill
needs it by name; avoid router-only skills that merely point to already
discoverable skills. Otherwise use a conditional reference. For a companion,
name the skill, required inputs and behavior if unavailable — never hardcode a
path into another skill's directory, since installation paths vary by host and
scope.

Update the source catalog for membership changes. `mask skill validate ID --json`
checks the fetched tap revision. To test local edits through MASK, use a
disposable tap containing the candidate commit.
