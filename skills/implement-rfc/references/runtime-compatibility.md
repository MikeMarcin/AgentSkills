# Runtime Compatibility

Adapter facts for current runtimes (refreshed 2026-12-12); not permanent skill
semantics. Remote-station transport facts live in `remote-station`'s
`references/runtime-compatibility.md`.

## Codex

Project custom agents live in `.codex/agents/*.toml` (setting `model`,
`model_reasoning_effort`, `sandbox_mode`, nested sessions). Generated agents:
- `sandbox_mode = "read-only"` for utility, scout and reviewer leaves;
  `"workspace-write"` for workers and `rfc-test-runner`.
- Nested sessions enabled only for `rfc-integrator`; `[agents] enabled = false`
  for every leaf (child-type allowlists remain policy where unenforced).
- Merge `config/codex-config.fragment.toml` into `.codex/config.toml` (cap of
  10 concurrent child threads; schedule only bounded useful lanes).
- **Limitation**: parent permission/sandbox overrides can widen children. Check
  `git status --short` after read-only work and reject unexpected writes.

## Claude Code

Custom agents live in `.claude/agents/*.md` (`permissionMode: plan` +
read-focused allowlist for utility/scout/reviewers; `acceptEdits` for workers
and test runner without Edit/Write tools; `Agent` listed only for
`rfc-integrator`, which must dispatch leaf roles in the foreground, several per
message for concurrency — see [nested child results](#nested-child-results-2026-09-11)).

- Parent permission modes can override a child's `permissionMode` — keep the
  parent narrow during read-only work and check `git status --short`.
  Unexpected repository-source writes from a test runner invalidate its result.
- Declared Claude floors: 2.1.321 (Fable 5.2), 2.1.284 (Sonnet 5.5), 2.1.280
  (Opus 5.5). Verify live serving separately; static worktree isolation stays
  off by default because a worktree subagent may branch from default branch
  rather than current `HEAD`. Bedrock uses `modelOverrides` per
  [Model routing](model-routing.md).
- Claude discovers skills in `.claude/skills/`, Codex in `.agents/skills/`;
  the renderer writes provider-specific agent adapters without duplicating
  skill payloads.

## Gemini (Antigravity App and CLI)

- **Skill discovery**: MASK links `.gemini/skills/<id>` (`~/.gemini/skills/<id>`)
  and manages `.agents/skills.json` (`~/.gemini/config/skills.json`) with
  resolved payload parents (`include_only`), because Antigravity skips
  workspace directory symlinks under `.agents/skills/`.
- **Native roles**: `.agents/agents/rfc-*.md` (`~/.gemini/config/agents/rfc-*.md`)
  with Antigravity frontmatter (`model`, `mainAgent`, `subagent`, `tools`).
- **Qualification**: `gemini` routes default to `inherit` (`effort: null`);
  override via `--routing-override` or a profile when needed. Live serving and
  subagent isolation remain `unverified` until qualified interactively.

## Long Sessions And Capability Fallback

Compaction can silently drop in-memory task lists mid-run: reorient from the
live issue board, closeout card, adopted milestone plan and `git log` rather
than memory. Re-invoking the skill with the same arguments recovers
`RFC_BASE_SHA` and the next eligible work.

When an adapter or capability is unavailable:
- Keep ordinary engineering local to the designated integrator (never silently
  substitute a low-cost coordinator); keep required independent review on the
  qualified native relay or pending, and report omitted lanes.
- If a model lacks `max` effort, use its strongest supported effort, report the
  downgrade and preserve full review scope.

## Native Coordinator Qualification Observations

Version output is not behavioral qualification; qualify in fresh normal
interactive sessions with disposable consumers (never `codex exec`, `claude -p`,
SDKs, permission bypass or global low-effort env vars). Follow
[Coordination handoff](coordination-handoff.md) for termination, duplicate/stale
mandates, cancellation and recovery.

### Desktop app Code tab observation (2026-09-10)

Claude desktop Code tab sessions varied by desktop build/session on whether
`SendMessage` was exposed (disabled or absent in two 2.1.260 sessions, later
loadable mid-session in desktop app 1.52386.0), independent of CLI version or
settings. Record at bind time whether the active session exposes `SendMessage`;
without it, run the fresh-dispatch dispositions in
[Coordination handoff](coordination-handoff.md#hosts-without-sendmessage).

### Nested child results (2026-09-11)

Nested children return through their `Agent` call; Claude strips `TaskOutput`
from every subagent, and an agent that ends its turn is not re-invoked when a
background child finishes (completions go to main or drop). Stray background
leaf commands outlive the leaf's report and can re-invoke it.
[Milestone integration](milestone-integration.md#3-assign-complete-slices)
therefore collects children inside the turn. Forward any stray leaf
completion's result verbatim when resuming its integrator (an `.output` file is
a raw transcript, not a report).

### Foreground dispatch and Monitor events (2026-09-11)

Observed in Claude desktop Code tab (2.1.266): `Monitor` events
queue behind a foreground dispatch and arrive as one batch only after the
`Agent` call returns (no in-session relay turns while blocked). A background `rfc-integrator`
(`run_in_background: true`) could still dispatch foreground leaves and return
their replies. A background integrator can therefore assign slices on this
host; [Progress relay](progress-relay.md) selects dispatch mode accordingly.
