---
name: cpp-architecture-rules
description: Check a C++/CMake project's architecture rules (effect owners, forbidden includes and calls, required code shapes, hash pins, CMake link ownership) with a fast fail-closed Python engine over a declared rule table. Use when writing, changing, porting or debugging a project's architecture or boundary gate, or adding a rule to one.
---

# C++ architecture rules

The engine reads each file once, lexes C++ without regular expressions, runs
every declared rule and fails closed. The consumer owns its rules; this
package owns the engine and never names a consumer.

Put `<skill>/scripts` on `sys.path` (the directory beside this `SKILL.md`) and
import `cpp_architecture_rules`. It refuses Python older than 3.13 with exit 2.
`python3 -m cpp_architecture_rules version` prints the engine version, the
rule kinds and the views; `... view FILE --view code` prints what a rule
reading that view sees.

## Consumer contract

Read `<consumer>/.mask/skill-config/cpp-architecture-rules/project.md` when
present: it names the entry point, the rule modules, the contract tests and
any project-specific views. A consumer keeps:

- an entry point that builds its `RuleSet`s and calls
  `cli.main(argv, {"gate": build})` (exit 0 pass, 1 violations, 2 usage or an
  incomplete check);
- rule modules: tables of declared rules plus named `Procedure`s;
- a contract that drives `harness.run_check` over in-memory trees and fails
  when `Coverage.uncovered` names a rule.

## Change a rule

1. Write the hostile fixture first: a contract case that must fire the rule,
   and one shaped like the tricky input (the effect named in a comment or a
   string, a raw string, an unterminated comment) that must not.
2. Declare the rule with a stable ID, the narrowest scope below a scan root,
   the view that matches the rule's intent and a `requires` literal. Read
   [rule kinds and views](references/rules.md) before choosing a kind or view.
3. Keep every pattern linear: a literal where possible, no nested
   quantifiers over overlapping text, atomic groups or possessive quantifiers
   where repetition must backtrack. Prove a doubtful one with
   `harness.timing_sweep` over hostile inputs.
4. Run the contract. Done when the new case fires the rule, the hostile case
   stays quiet, coverage names nothing, and the gate passes on the real tree
   with and without `--no-prefilter`.

Before porting a grep, CMake or other regex gate to this engine, read
[porting a gate](references/porting.md): a straight translation changes
results.

## Engine development

Tests: `python3 -B -m unittest discover -s <skill>/tests -p 'test_*.py'`.
None skips on any platform. `tests/sample_rules.py` over `tests/corpus` uses
every rule kind once and is the worked example.
