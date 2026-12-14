# Local usage capture

From a project root, run:

```sh
python3 .agents/skills/implement-rfc/scripts/usage.py
python3 .agents/skills/implement-rfc/scripts/usage.py --mask-projects
```

The first selects the invocation cwd's nearest `.mask.json` inside its Git
worktree (or the worktree itself; outside Git, an enclosing `.mask.json`). The
script's installed location never selects scope, and no `implement-rfc` board
is required. `--mask-projects` queries `mask list --all --json` once (project
registrations/worktrees kept distinct; personal registrations excluded; missing
MASK refuses without broadening).

Key flags:
- `--dry-run`: inspect resolved roots without reading history or writing a ZIP.
- `--project LABEL=PATH` / `--alias LABEL=OLD_PATH`: explicit current/historical
  paths; `--include-worktrees` cannot combine with `--mask-projects`.
- `--days`, `--since`, `--until` (date-only is UTC; end is exclusive),
  `--claude-home`, `--codex-home`, `--out` (existing output preserved).
- `--mask-python-entrypoint /abs/path/ManageAgentSkills/mask.py`, `--mask-home`.

Default capture reads 7 days of local Claude and Codex history into a new ZIP
under the platform's user-local `implement-rfc/usage` directory. Inspect
`SUMMARY.md`, `coverage.json` and `manifest.json` before sharing. Default
output omits raw prompts, commands, source, reasoning and credentials
(`--include-task-text` opts into sensitive previews; ordinary capture never
uploads, runs a model, reads live quota or alters provider settings; never
commit private archives).

Exit codes: `0` usable archive (including partial/empty), `3` partial/empty
under `--strict` (retaining ZIP), `2` fatal error, `130` interrupted (cleans
only its unfinished output). Missing history is unknown, not zero usage.
File inventory rows cap at 10,000; token observations remain unsummed until
reconciled.

For **quota snapshots** (`usage_quota.py`), **offline accounting/reports**
(`usage_report.py`) or **multi-arm strategy studies**, read
[Usage accounting and studies](usage-accounting.md).
