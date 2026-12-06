---
schema: "implement-rfc.card.v1"
id: "ASK-0151"
title: "Add the cpp-architecture-rules engine skill"
status: "Done"
rfcs: []
depends_on: []
metadata: {"requested_on":"2026-12-06","consumer_card":"BetterPullReview:BPR-2516","reservation":"docs/issues/_reservations/ASK-0151--ASK-0151--23d9367200d8.json","baseline":"06515938602848c3133bc14ba8804ea81a54e991"}
acceptance: [{"criterion":"AC1","outcome":"pass","revision":"7bfb806164dfd6e9f01f8a2b2c455dd0aed7b75f","evidence":{"kind":"command","detail":"Package follows the clang-split-refactor layout (SKILL.md, scripts/cpp_architecture_rules run with python3 -m, references/, agents/openai.yaml, tests/ with a bundled corpus, MIT LICENSE) and is registered in mask-source.json and README; scripts/run_tests.py (Python 3.11 venv, engine tests through a discovered 3.13+) exit 0 with cpp-architecture-rules 35 OK and none skipped; verify_documentation 0 structural violations; validate_portable_agents --source-only valid."}},{"criterion":"AC2","outcome":"pass","revision":"7bfb806164dfd6e9f01f8a2b2c455dd0aed7b75f","evidence":{"kind":"command","detail":"Lexer (plain search, no regex, no recursion) and six views; rule kinds EffectOwner/Forbid/Require/Count/Exists/Sha256/OnlyFiles/CMakeRequire/CMakeForbid/Procedure each fired by sample_rules over the corpus with Coverage empty; fail-closed tests for an unreadable file, a rule exception, an empty required scope and an unevaluated rule (exit 2); hostile inputs (400,000-character comment, 1 MB literals, unterminated comment, raw strings, lone CR, NUL, invalid UTF-8, digit separators) each under 0.30 s against a 5 s limit on macOS; tests pass on Python 3.13, 3.14 and 3.15."}},{"criterion":"AC3","outcome":"pass","revision":"7bfb806164dfd6e9f01f8a2b2c455dd0aed7b75f","evidence":{"kind":"command","detail":"check_package_privacy.py lists cpp-architecture-rules with betterpullreview/bpr/mikemarcin: 0 findings; negative control with BPR written into references/porting.md reported a finding and exit 1. Importing the package on Python 3.9.6 and 3.12.15 exits 2 naming 3.13, the version found and its path."}}]
---

# Add the cpp-architecture-rules engine skill

A generic, fail-closed engine for C++/CMake architecture gates, packaged as
`skills/cpp-architecture-rules` after the `clang-split-refactor` precedent.
Requested by BetterPullReview RFC-BPR-0135 (consumer card BPR-2516), whose
owner decided on 2026-12-06 that the engine lives in AgentSkills and is
consumed through MASK. Owner, 2026-12-06, on integrating it: "Yes, merge and push".

- AC1: The package follows the `clang-split-refactor` layout, is registered, and passes the test runner, documentation and portable checks with no engine test that skips.
- AC2: The lexer, views, declared rule kinds, prefilter, fail-closed engine and harness behave as `SKILL.md` and `references/rules.md` state, including hostile inputs under a fixed limit.
- AC3: The package names no consumer (enforced by the package privacy check) and refuses Python older than 3.13 with exit 2.

## Verification

Implementation commit `7bfb806` (rebased onto the ASK-0151 reservation `81bc287`;
first written as `10f70e9` on `claude/cpp-architecture-rules-engine`). Windows
and Linux runs of the engine tests are recorded by the consumer (BetterPullReview
BPR-2523); CI runs Linux with Python 3.13 on `PATH`.
