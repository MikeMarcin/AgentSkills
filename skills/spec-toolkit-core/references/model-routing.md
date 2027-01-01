# Model Routing And Updates

`config/routing.json` v2 is the authoritative source for coordinator session
routes (`session_routes`) and delegated engineering routes (`assignments` /
`providers`, covering Codex, Claude and Gemini). Rendering never changes the
active session. Bind the integrator independently of the coordinator (explicit
task choice → preserved owner choice → `integration` default); the coordinator's
session route is never an implicit engineering override.

- **Exact model IDs, efforts and minimum versions**: read `config/routing.json`
  and `config/routing-profiles.json`. Native adapters preserve requested efforts
  without silent clamping or automatic upgrades/credit purchases; Codex
  companion `max`→`xhigh` handling is in [codex-lanes.md](codex-lanes.md).
- **Quota fallback**: after a confirmed Fable model-quota refusal, follow
  [Quota fallback](quota-fallback.md).
- **Role contracts & critical review**: see
  [delegated execution](delegated-execution.md) and
  [verification and closeout](verification-and-closeout.md).
- **Native dispatch arguments**: generated custom roles already bind model and
  effort — omit optional per-call overrides (`model: sonnet`/`opus` aliases). If
  a host requires explicit fields, pass only the authorized exact pair and
  verified capability; inability to express it is a capability gap.

## Lane Runtime Selection

In a Claude Code primary session, native Claude agents are default;
`scripts/codex_lane.py` launches the canonical role's Codex route (read
[codex-lanes.md](codex-lanes.md) first):
- Prefer the opposite model family from implementation for independent review
  when available (for critical review of a Claude deep-worker diff, prefer the
  Codex Astra lane since Claude deep worker and critical reviewer share Fable).
- Use `sdd-reviewer-critical` instead of `sdd-reviewer` for a named material
  risk (never both as a pipeline). A second review requires an unresolved
  material concern or explicit request; adjudicate by direct evidence.
- Prefer Codex for mechanical bulk (`sdd-utility`/`sdd-test-runner`) when
  allowance economics favor it. The designated integrator never runs through
  `codex_lane.py`; it launches lanes only.
- When cross-family launch is unavailable, use the native reviewer and record
  the limitation per [codex-lanes.md](codex-lanes.md).

## Claude Through Bedrock

Keep generated Claude agent files unchanged with canonical Anthropic model IDs.
Map IDs to approved inference-profile ARNs via Claude Code's `modelOverrides`
setting (organization-managed settings or `.claude/settings.local.json`, using
`config/claude-bedrock-model-overrides.example.json` as template). Keep account
IDs and private ARNs out of the portable skill and generated agents. Do not set
`CLAUDE_CODE_SUBAGENT_MODEL`, which overrides every subagent's model. Verify
effective routes on the target Bedrock host.

## Rendering, Adoption And Model Updates

Rendering injects each role's model and effort into its startup banner (`none
(unsupported)` when unsupported). For owned adapter retirement, active sessions,
pins and rollback, use [scoped adoption](role-adoption.md).

- **Source authors**: after edits in canonical `spec-toolkit-core`, run
  `scripts/render_runtime_adapters.py --write-source-manifest`, then
  `scripts/validate_portable_agents.py --source-only`.
- **Standalone consumer / candidate overlay**:
  ```sh
  python3 .agents/skills/spec-toolkit-core/scripts/render_runtime_adapters.py --repo-root ROOT [--routing-override OVERLAY.json] [--check]
  ```
  Pass `--integrator-route FILE`, `--preserved-integrator-route FILE` and
  `--capabilities FILE` when overriding integrator routes; unknown or
  unsupported pairs refuse without clamping. Preserve active assignments and
  ownership markers; direct rendering refuses MASK-managed destinations.
- **Promoting a new model**: test via `--routing-override` in a temp root, run
  adapter tests/drift checks, evaluate representative utility/scout/review/
  implementation work (unless explicitly owner-directed on documented public
  evidence, stating which local evals were skipped), then update
  `config/routing.json` and `verified_as_of`, render, validate and commit
  together while keeping the prior revision in Git for rollback.
