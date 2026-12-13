# Import an RFC pack

Use only to bring supplied work onto the live board or resume that operation.
The project integrator owns import on `main`. For personal storage use the
selected tracker and its guards. Resolve the keys below from the consumer's
`project.json`. Drafting, interviewing or inspecting a pack grants no live
write authority.

1. Inventory the original RFCs, cards, manifest, entrypoint, order and support
   files. Use the pack's order unless the user supplied one. Run the installed
   `scripts/milestone_plan.py discover --source-root PACK --repo-root ROOT`.
   Resolve an explicit `--plan` relative to the source root. Follow
   [plan discovery](milestone-plans.md#resolve-and-bind) for absent, invalid
   or legacy results. Never treat invalid input as an absent plan.
2. Reconcile each item against the live board. Record the pre-implementation
   baseline. Reserve collision-free live IDs through `<allocate_id_command>`.
   Remap filenames, frontmatter, dependencies and cross-references together.
   Advance the next-ID source past the imported block. Keep provisional IDs
   in the original packet.
3. For an authored plan, preserve grouping, order, outcomes and exits.
   Use `adopt --source-root PACK --repo-root ROOT --id-map FILE` with the real
   source-relative ID map. Keep one canonical JSON under
   `<rfc_root>/plans/<plan-id>/` and generate `MILESTONES.md` from it.
   For interrupted adoption, reconcile reservations and published files
   before retrying with the original source and map.
4. Retain the packet under `<rfc_root>/assets/<pack>/`. Exclude local editor
   files, build products, caches, transient logs, credentials and inspection
   screenshots. Record exclusions, mapping, baseline SHA and destinations
   beside it in `<pack>.LIVE_IMPORT.md`.
5. Commit the live documents, cards, plan, counter and provenance together.
   Run the consumer's `<structure_gate>`. For **import only**, report the
   mapping, commit and check results and stop before claims, lane setup or
   product changes. When execution is also authorized, continue in the same
   context under the selected recipe.
