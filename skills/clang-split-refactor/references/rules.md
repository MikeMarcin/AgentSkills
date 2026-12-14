# Extraction & verification rules

Actionable rules and manual edge cases that libclang or automated extraction
cannot verify for you.

- **Parse a second configuration (`--alt-build`)**: libclang sees only active
  `#if` branches. A helper used only under `BUILD_TESTING` looks private unless
  analyzed under both configs; still build both configs afterward.
- **Macro guards and defining headers**: Guard generated includes only with
  `-D` command-line or platform macros (which have uniform value across files),
  never macros defined in a project header that may not be included yet. When
  moved code tests `#if PROJECT_MACRO`, ensure the header defining that macro
  is included before the test (an undefined macro silently evaluates to `0`).
- **Keep `constexpr`, deduced returns and mutable header vars valid**: If
  hand-editing extracted headers, keep `constexpr` and `auto`-return functions
  defined in headers (`inline` on deduced functions) and mark moved mutable
  header variables `inline` to avoid duplicate link symbols.
- **Pinned spans stay put**: Code covered by a digest, security review or
  contract test must stay out of every move group even if byte-identical.
- **Zero-overhead & ADL caveats**: Without LTO, inlining requires caller and
  non-inline callee in one TU, or the callee `inline` in a shared header
  (`--support-inline`, `hoist-helpers`, `ipp`). Verify with `xtu-gate` on Debug
  objects. Inline groups move anonymous helpers into `<stem_snake>_detail` and
  qualify external calls from the AST — qualification disables ADL, so any
  overload found only through ADL needs a manual fix, and out-of-line members
  of a hoisted class must join its group.
- **Install `.ipp` files**: Bodies moved to `<Header>.ipp` are part of the
  header's interface; add `*.ipp` to every consumer install/package glob that
  ships `*.h`/`*.hpp`.
- **Update source-scanning tests**: Contract tests that count call sites or
  list members in one file miss split files. Concatenate the source + split
  `.cpp` files for call counts (exclude headers to avoid declaration hits),
  include headers minus `#include` lines for member inventories, and copy split
  files in temp-tree test fixtures.
- **Build discipline & clean regeneration**: Build both configurations and stop
  on failure (never pipe a build gate through `tail`, which hides exit codes,
  or test stale binaries). When the base branch moves, reset to the new base,
  adjust the plan and regenerate instead of hand-merging generated files.
