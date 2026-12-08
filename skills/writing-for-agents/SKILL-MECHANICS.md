# Skill mechanics

The skill-specific branch of [`writing-for-agents`](SKILL.md): what changes when the document is a skill (the portable package, the selection that replaces the invocation choice, and splitting). Everything else about writing it is the universal reference in `SKILL.md`.

## Portable package

A shared skill is a plain package, which MASK deploys unchanged for Claude, Codex and Gemini at project or personal scope:

- `SKILL.md` frontmatter carries a portable lowercase `name` equal to the package directory, a `description` on one plain or quoted line (multi-line block scalars fail validation; quote a value containing `: ` or ` #`), and optional `disable-model-invocation: true|false`, `license`, `compatibility`, or flat `metadata`.
- Supporting files stay inside the package as regular files, conventionally under `references/`, `scripts/`, `assets/`, `agents/` and `tests/`.
- Host activation controls fail validation: tool grants, hooks, MCP, plugins, forked context, and dynamic shell preprocessing. Generated host configuration, such as native role files, is produced outside the package.

`mask skill validate ID --json` reports the exact accepted subset and outranks this summary.

Keep consumer facts out of the package: a consumer's paths, commands and rules live in its `.mask/skill-config/<id>/` context, which the skill reads at run time. Bundled scripts resolve relative to the installed skill; consumer paths resolve relative to the consumer.

## Invocation

A package chooses between **model-invoked** and **user-invoked** (manual-only):

- **Model-invoked (default):** omit `disable-model-invocation` (or set `false`). The `description` is the skill's top-level context pointer, forced to stay loaded at all times: permanent context load in exchange for discoverability, and the human can still type the skill's name. Write it model-facing, carrying the trigger branches (the pointer-writing rules in `SKILL.md` apply in full). A model-invoked skill whose content is all reference is also one home for shared reference: another skill can invoke it.
- **User-invoked (manual-only):** set `disable-model-invocation: true` in `SKILL.md` frontmatter (for Claude) and `policy: { allow_implicit_invocation: false }` in `agents/openai.yaml` (for Codex). Strip trigger lists from `description` and write a concise one-line human-facing summary instead. Keep in mind that hosts without a manual-only switch (such as Gemini) still see `description`, so keep it short.

Selection still carries the primary context-load decision: select a skill only where its work happens, through a project declaration for one project's workflow or a personal selection for work done everywhere; a scope that does not select a skill pays nothing for it.

Reach another package by naming its skill, as implement-rfc names attended-review and wizard, never by a path into its directory: install roots differ by host and scope, and the other package may not be selected there. State what the receiving skill needs; a handoff is not an import dependency.

## Splitting by invocation

The invocation cut of splitting (the sequence cut lives in `SKILL.md`): split off a skill when you have a distinct leading word that should trigger it on its own (a trigger word you actually use in your prompts), or another skill must reach it by name. You pay context load for the new always-loaded description in every scope that selects it, so that independent reach has to be worth it.

Otherwise keep one public skill with plain subordinate references: runtime roles, branch procedures and templates are references or generated configuration, not discoverable skills.

## The human index

With every selected package carrying a description, a **router skill** that only names other skills adds its own context load and removes none. The piled-up cognitive load lives in the catalog instead: the source README's skill table and `mask skill list`. Keep that current, and prune selections rather than adding a skill to remember them.
