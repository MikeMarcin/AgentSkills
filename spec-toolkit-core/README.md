# spec-toolkit-core

The code and instructions shared by drafting and implementing specifications: project settings,
issue cards and their checks, tracker commands, plans, continuation and evidence. It has no user
command. What each command is for is in [Specs, RFCs and issues](../docs/specs/specs-rfcs-issues.md).

**Edit it here.** MASK installs each skill alone and knows no dependencies between them, so
`implement-rfc` carries a generated copy of the code at the same paths, and each command carries
the instructions it uses. After an edit, from the repository root:

```sh
python3 -B scripts/sync_toolkit_core.py --write
python3 -B skills/implement-rfc/scripts/render_runtime_adapters.py --write-source-manifest
```

Without `--write` the first command only checks. It names a copy that differs, and fails if
anything here imports a module that belongs to `implement-rfc`.

| Instructions | Say how to | Copied to |
|---|---|---|
| [`work.md`](references/work.md) | Start, bound and hand over work | `implement-issue`, `implement-spec`, `implement-rfc` |
| [`specs.md`](references/specs.md) | Tell what was accepted, put it in place, link work to it, notice changes, say what is left and close an RFC | The same three |
| [`drafting.md`](references/drafting.md) | Ground a draft and propose a change to a spec | `author-spec`, `author-rfc` |

The list of copies is in [`sync_toolkit_core.py`](../scripts/sync_toolkit_core.py). Links in these
files must work inside each package, so they point only to each other. `TOOLS` stands for the
installed `implement-rfc` package.

| Modules | Responsibility |
|---|---|
| `project_config` | Finds the project and reads its settings |
| `board_model`, `issue_board`, `allocation`, `file_issue`, `audit_board`, `tracker_capabilities` | Cards in Git: rules, moves, claims, numbers and filing |
| `board_client`, `board_git`, `board_shadow` | The [board service](../services/board/README.md)'s client, its record in Git, and the hooks in the commands above |
| `personal_*` | A private tracker outside the product repository |
| `shared_*` | A tracker shared through local coordination |
| `milestone_plan`, `milestone_plan_contract` | Plans: their format, adoption and lookup |
| `milestone_continuation`, `milestone_state` | Handing work over and resuming it |
| `record_evidence` | Saving what a check showed |
| `spec_links` | Finds named checks in a spec, and shows what changed in the specs a card links to |
| `toolkit` | Preview of records from other skills |

What only implementing an RFC needs stays in `implement-rfc`: strategies, roles, routing, lanes,
usage and milestone checkpoints. The tests stay there too, because they check the copy that
people install. The board service's tests use the code here.
