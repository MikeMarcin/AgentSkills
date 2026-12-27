# spec-toolkit-core

The code shared by drafting and implementing specifications: project settings, issue cards and
their checks, tracker commands, plans, continuation and evidence. It has no user command.

**Edit it here.** MASK installs each skill alone and knows no dependencies between them, so
`implement-rfc` carries a generated copy at the same paths. After an edit, from the repository
root:

```sh
python3 -B scripts/sync_toolkit_core.py --write
python3 -B skills/implement-rfc/scripts/render_runtime_adapters.py --write-source-manifest
```

Without `--write` the first command only checks. It fails if the copy differs, or if anything
here imports a module that belongs to `implement-rfc`.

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
| `toolkit` | Preview of records from other skills |

What only implementing an RFC needs stays in `implement-rfc`: strategies, roles, routing, lanes,
usage and milestone checkpoints. The tests stay there too, because they check the copy that
people install. The board service's tests use the code here.
