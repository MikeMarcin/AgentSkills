---
id: "RFC-ASK-0022"
title: "Gemini and Antigravity support for MASK, implement-rfc and attended-review"
status: "Auto-Verified"
---

# Gemini and Antigravity support for MASK, implement-rfc and attended-review

Extend the shared `AgentSkills` library to work cleanly on Gemini hosts (Antigravity and Gemini CLI) alongside Claude Code and Codex, paired with `RFC-MASK-0028` in `ManageAgentSkills`. `remote-station` remains Claude/Codex-only in this scope until live Antigravity Remote Control / `agy` CLI launch semantics are qualified.

## Scope

1. **`manage-agent-skills` and repository guidance**:
   - Keep `skills/manage-agent-skills/SKILL.md` concise and host-neutral (following `writing-for-agents`), naming `gemini` targets and discovery-manifest preservation without duplicating `mask capabilities --json`.
   - Update `README.md` ignore/setup guidance for `.gemini/skills/`, `.gemini/agents/rfc-*.md`, `.agents/agents/rfc-*.md`, and `.agents/skills.json`.
   - Verify `scripts/verify_mask_examples.py` and `scripts/verify_rfc_bundle.py` against the updated `ManageAgentSkills` checkout.
2. **`implement-rfc`**:
   - Add the `gemini` provider to `config/routing.json` (role classes and `session_routes.rfc-coordinator`) and `config/strategy-catalog.json` (`"gemini": "unverified"`).
   - Extend `scripts/render_runtime_adapters.py` and `scripts/prepare_mask_roles.py` to render distinct host-valid role files: strict Gemini CLI agents (`.gemini/agents/rfc-*.md` with `name`, `description`, `model`, optional `max_turns`, and Gemini CLI built-in `tools`) and Antigravity custom agents (`.agents/agents/rfc-*.md` project / `~/.gemini/config/agents/rfc-*.md` user with `name`, `description`, `model`, `mainAgent`, `subagent`, and Antigravity native `tools`). Update `mask-workflow.json` (project and user scopes plus `coordinator-implementer` profile using MASK's `antigravity` role surface) and refresh `generated/portable-manifest.json`.
   - Document Gemini CLI and Antigravity runtime behavior in `references/runtime-compatibility.md` and keep `references/strategies/coordinator-implementer.md` host-neutral.
3. **`attended-review`**:
   - Add an Antigravity / Gemini CLI section to `references/driver-wait.md` (manual resume default until qualified; background command wait shape for Antigravity qualification).
4. **Host-neutral wording across portable skills**:
   - Remove Codex/Claude-only phrasing in `instamat-image-to-pbr`, `code-simplifier`, `writing-for-agents`, `concept-art-approval-pipeline`, `trellis-image-to-3d`, `attended-review`, and `wizard`.

## Implementation acceptance

- **RFC-ASK-0022-AC01** — `implement-rfc` validates and renders distinct host-valid Gemini CLI roles (`.gemini/agents/rfc-*.md`) and Antigravity custom agents (`.agents/agents/rfc-*.md` project / `~/.gemini/config/agents/rfc-*.md` user) alongside `codex` and `claude` via `render_runtime_adapters.py` and `prepare_mask_roles.py`, passes `validate_portable_agents.py --source-only`, and `mask-workflow.json` declares both Gemini CLI and Antigravity roles for project and user scopes.
- **RFC-ASK-0022-AC02** — `manage-agent-skills` and `attended-review` instructions follow `writing-for-agents`, cover Gemini/Antigravity discovery manifests and driver-wait fallback honestly (without claiming unverified live qualification), and host-neutral wording updates pass all skill unit tests.
- **RFC-ASK-0022-AC03** — Offline AgentSkills tests (`scripts/run_tests.py`, `scripts/verify_documentation.py`) and companion MASK integration checks (`scripts/verify_mask_examples.py`, `scripts/verify_rfc_bundle.py` against the `RFC-MASK-0028` checkout) pass in disposable fixtures.

Closeout: [ASK-0146](../issues/60-done/ASK-0146-gemini-support.md).
