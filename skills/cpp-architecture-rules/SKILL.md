---
name: cpp-architecture-rules
description: Build, port or debug C++ and CMake architecture checks with the bundled Python rule engine.
---

# C++ architecture rules

Use Python 3.13+ with the skill's `scripts` on `sys.path`. Read the consumer's
`.mask/skill-config/cpp-architecture-rules/project.md` when present. Keep its
entrypoint, rule tables, named procedures and contract tests in that project.
The wrapper builds `RuleSet`s through `cli.main(argv, {"gate": build})`.
Exit 0 passes, 1 reports violations and 2 means usage error or incomplete check.

Before migrating an existing gate, read [porting](references/porting.md).
For changes, inspect [rule kinds and views](references/rules.md).
`python3 -m cpp_architecture_rules version` lists capabilities,
`rules MODULE:FUNCTION` lists registered rules and
`view FILE --view code` shows the rule input.

1. Start with an in-memory `harness.run_check` case that must fire and a
   plausible lookalike that must stay quiet, such as a call inside a raw string.
2. Give the rule a stable ID, narrow scope and matching view. Only prefilter
   on literals present in **every** match. Prefer literal or linear patterns.
   Check doubtful regexes with `harness.timing_sweep` on hostile input.
3. Check both cases and empty `Coverage.uncovered`. Run the real gate with
   and without `--no-prefilter`. Require matching diagnostics and a passing
   tree before declaring success.

For engine work use `tests/sample_rules.py` with `tests/corpus` and run
`python3 -B -m unittest discover -s <skill>/tests`.
