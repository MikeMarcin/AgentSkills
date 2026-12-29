# Checker contract

## Purpose

Express executable interface promises alongside ordinary C++20 source.
Keep normal builds, public declarations and ABI unchanged. Replacing the
reserved comment delimiters with spaces exposes native C++26 syntax in
place. `show FILE` writes this migration preview to standard output.
The checker leaves source files and project build outputs untouched.

GCC owns expression semantics and contract enforcement. The checker
recognizes markers, prepares the build, checks coverage and interprets
observed results.

## Contract selection

Use preconditions for caller obligations, postconditions for guarantees
on normal return and `contract_assert` for invariants at a particular
execution point.

Preserve supported error paths. In the [quota example](../examples/quota.hpp),
a negative request violates a precondition. A request beyond the available
balance is valid. The [test](../examples/test.cpp) checks that `reserve`
returns false and leaves the balance unchanged.

## Evidence

| Result | Required evidence |
|---|---|
| Recognized | `show` finds a genuine marker with valid clause structure. It checks all branches without expanding macros. |
| Active | The clause survives preprocessing in a selected translation unit. |
| Well-formed | GCC accepts the contract-enabled compilation in `check` or `run`. |
| Exercised | A focused test reaches the relevant behavior. |

`check` can expose violations during required constant evaluation.
Successful compilation establishes no general proof of runtime correctness.

Both `check` and `run` require active markers. Use `--require path` for every
marker in a file, or repeat `--require path:line` to select branches. The
checker counts active sites across the selected units. A required inactive
or unreferenced header fails even if another file has checks.

A passing test establishes its observed outcome. For example, the quota
test can pass with `--require quota.hpp:4` because the precondition on
`slots` is active. The test calls only `reserve`. The active count gives
no evidence that the program evaluated the predicate on `slots`.

## Failure and incomplete evidence

An unavailable compiler, ineffective enforcement, missing required site,
skipped test or absent completion evidence prevents success. When GCC 16+ is
missing, the error ends with a `Setup:` suggestion. It names a suitable GCC
already on the machine or an install command from Homebrew or apt. The
checker only looks and never installs anything. An intentional
violation succeeds only when the native handler reports the expected
source location, contract kind and terminating enforcement outcome.
See [Interpret the result](#interpret-the-result) for exact checks and exit codes.

## Incremental operation

Reuse the [project's compilation context and test entrypoint](#use-a-project-build).
With `--cache`, changes to an included header invalidate affected units
while preserving unaffected compilation results. Each `run` links a
separate executable and runs the requested case again.

## Observable acceptance checks

Use the [fixtures](../examples/) and [checker tests](../tests/test_contracts.py)
to verify these outcomes.

1. Ordinary C++20 builds retain their externally visible behavior and
   symbols with annotations present.
2. Literal and ordinary-comment lookalikes remain untouched.
3. A required inactive marker fails coverage validation.
4. A violated `constexpr` initializer fails compile-only checking.
5. A runtime-only regression compiles and fails its focused test.
6. An ordinary assertion or skipped test cannot satisfy an expected
   contract violation.
7. Editing a shared header invalidates its selected dependents while
   preserving an unrelated cached unit.

## Try it

From this skill's directory, use Python 3.11+ and a local native GCC 16+
C++ driver with its matching libstdc++ and default handler. Select it with
`--cxx PATH` after the command or set `CXX` to one executable. The default
is `g++-16`. If you don't have one, `probe` suggests how to get it. No Python dependencies or companion skill are needed.

```sh
checker="$PWD/scripts/cpp_contracts.py"
cd examples
cache="$(mktemp -d)"
python3 "$checker" probe
python3 "$checker" show quota.hpp
python3 "$checker" check --cache "$cache" --require quota.hpp quota.cpp test.cpp
python3 "$checker" run --cache "$cache" quota.cpp test.cpp --expect-output 'quota cases passed'
python3 "$checker" run --cache "$cache" quota.cpp test.cpp --expect-violation quota.hpp:11 -- negative
python3 "$checker" check negative.cpp  # expected exit 1 at quota.hpp:4
```

The last command requires a constant result from invalid input. For a
behavioral regression, try subtracting one extra unit in a temporary
`quota.cpp`. The first check still passes. The positive run now reports
`quota.cpp:9` when the request exactly exhausts the quota. Restore the
subtraction and rerun the same test. Keep the refusal case too.

## Markers and diagnostics

Use one clause per marker. Repeat `//%` on each adjacent continuation line,
or use a single `/*% ... */` block. Parentheses in literals are fine. A
formatter's `// % pre(...)` also works. Keep explanatory comments separate.
Inspect the formatted preview for dropped markers. Only the assertion
statement includes its semicolon inside the marker. Reference a by-value
parameter in a postcondition only if declared const. Prefer short named
predicates for complex expressions.

The standalone lexer distinguishes literal, comment and code regions. It
does not implement the preprocessor. Avoid markers on directives, macro
arguments, line splices, nested comments and user line remapping. Use UTF-8
with LF or CRLF. GCC's directives-only pass selects active includes, guards
and branches before exposing clauses. A second preprocessing check looks
for the native keywords at the expected locations after expansion. GCC
compiles with the original line maps and byte columns. For runtime reports
the checker recovers the keyword column from the unique marked site.
Keep one contract per line for negative tests.

## Use a project build

Use a trusted native GCC configuration. Generate headers and build unchanged
dependencies with the project's own build first. Select the implementation,
test main and relevant header users from the target's dependency graph.
For example, with a GCC compilation database in `build` and a test main
in `test.cpp`, run from the project root:

```sh
python3 "$checker" check -p build --require include/count.hpp --cache "$cache" src/count.cpp test.cpp
python3 "$checker" run -p build --require include/count.hpp --cache "$cache" \
  src/count.cpp test.cpp --link-arg build/lib/libgtest.a --link-arg=-pthread \
  --expect-output '[  PASSED  ] 1 test.' -- --gtest_filter=Count.ExactLimit
```

* Each selected source needs one plain GCC record. The CLI uses its working
  directory, includes, defines and supported platform, warning and code
  generation options, dropping existing standard, output and dependency
  flags. Unknown flags and ambiguous records fail. For a small fixture omit
  `-p` and repeat `--flag=-Iinclude` or `--flag=-DFEATURE=1`. Wrappers, response
  files, modules, PCH and cross execution are outside this adapter.
* Pass the whole affected set explicitly. The checker never infers a full
  link graph. Keep annotated declarations consistent across units. Avoid
  linking stale or unchecked definitions of the same interface. Repeat
  `--link-arg` for compatible libraries in link order. Arguments after
  `--` go to the executable in the caller's directory. Use trusted tests.
* Use a private disposable `--cache` per configuration. Each call preprocesses
  the selected units in place, without copying a source tree. Successful
  checks and objects are keyed separately by compiler, arguments, checker
  code and preprocessed contents including headers. A changed header
  invalidates affected units. Runs always relink and execute. The cache
  retains earlier entries until discarded. Omit it for temporary outputs.

## Interpret the result

The [GCC options](https://gcc.gnu.org/onlinedocs/gcc/C_002b_002b-Dialect-Options.html)
are `-std=c++26 -fcontracts -fcontract-evaluation-semantic=enforce`.
`check` uses `-fsyntax-only` and probes a good and a rejected constexpr
initializer. `probe` and `run` also execute one good and three bad controls.
A negative case needs SIGABRT plus a GCC predicate-false report with the
expected file, line, kind, enforce semantic and terminating status. A
positive case needs exit zero and a case-specific completion message.
Exit 77, common skip and zero-test messages, and absent evidence fail.
Use a focused runner that exposes these outcomes directly.

Exit 0 means the requested check succeeded, 1 a compile, link or test
failure, and 2 invalid usage or incomplete evidence. Treat both nonzero
outcomes as failures. GCC's implementation is experimental. With GCC 16.2
on macOS, a lambda in a constructor precondition caused a compiler crash
where a named predicate worked. A false precondition in a `static_assert`
operand was also missed in a small probe. Use an isolated `constexpr`
initializer as a negative control and verify the runtime boundary too.
