---
name: clang-split-refactor
description: Split large C++ files, outline classes or hoist helpers with libclang and compile_commands.json while preserving behavior and inlining.
---

# Clang split refactor

Use the installed `scripts/clang-split` launcher for all subcommands below.
Start with `doctor`.
Override discovery with `CLANG_SPLIT_LIBCLANG` or `LLVM_CONFIG` if needed.
Read the consumer's `.mask/skill-config/clang-split-refactor/project.md` when
present for builds, pinned spans, registration, formatting and performance
policy. Keep project-specific automation in [consumer adapters](references/project-adapters.md).

## Plan the move

Configure a normal build B and a second B2 flipping the largest relevant option.
Both need `compile_commands.json` (CMake flag `-DCMAKE_EXPORT_COMPILE_COMMANDS=ON`).
Clang sees only active branches. Preserve unparsed platform code and flag
those builds for native verification.

Use `outline SRC --build B` and `analyze SRC --build B --class-line N` to find
boundaries. Outline a dominant class into its own stem first. For a full split,
run

```sh
clang-split analyze SRC --build B --alt-build B2 -o graph.json
clang-split segment graph.json --max-lines 1500 -o segs.json
```

Review cohesion. Map segment indices in `names.json` to responsibility names.
Repeated names merge. Keep one group in the source with `null`. Write the
consumer settings in `base.json` using the [plan schema](references/plan-schema.md).

```sh
clang-split plan graph.json segs.json names.json --base base.json --support STEM --ceiling 2000 -o plan.json
```

Without LTO preserve inlining unless the consumer allows overhead. Add
`--support-inline` for header-only shared helpers and regroup until
`cross_tu` is empty. Tune segmentation to clear `over_ceiling` after private
helpers land. Name split support groups by subject.

For smaller moves, preview `hoist-helpers SRC NAME... --build B --stem STEM`
for a private inline header or `ipp HEADER --build B [--tu SRC]` for a body
inventory (`ipp` moves non-template, non-`constexpr`, explicit-return inline
member bodies; templates, `constexpr` and deduced returns stay in the header).
Select bodies with `--entity KEY` or `--all` before `--write`. Ship generated
`.ipp` files with the headers.

## Extract and verify

Run `extract plan.json` without writing. Inspect sizes, notes, unresolved
includes and the registration hook. Preserve pinned spans. For macro guards,
inline-group ADL/qualification, deduced/`constexpr` helpers, `.ipp` packaging
or source-scanning test updates, read [move rules](references/rules.md). In
particular, include the header defining a macro before testing it in the new
file, and keep `constexpr` and deduced returns visible to callers.

Run `extract plan.json --write` (also runs registration), then
`prune-includes plan.json --write` and the project formatter. Check source
header retention, build lists and source-scanning tests. Review the diff as
a move. Regenerate from a clean candidate if the base changes.

Build both configurations before testing. Stop on a failed build to avoid
testing stale binaries. Keep sources fixed while tests run and preserve gate
exit codes. For zero-overhead moves, build Debug and run
`xtu-gate --build DEBUG SRC NEW.cpp...` over every affected translation
unit. Require empty `cross_tu` except consumer-approved `--allow` matches.
This check needs POSIX `nm` on ELF or Mach-O. Report unsupported targets.
