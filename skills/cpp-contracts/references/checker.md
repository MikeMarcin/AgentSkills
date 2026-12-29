# Checker contract

The source of truth is a C++20 file. Replacing each reserved comment
delimiter with spaces exposes a C++26 declaration or statement in place.
Neither invocation changes the file, project build outputs or installed ABI.

* `show` writes the migration preview for one file. It checks marker shape
  in all branches without expanding macros or interpreting expressions.
* `check` asks GCC for syntax and semantics, including required constant
  evaluation. A bad runtime input alone still compiles.
* `run` builds the selected units with enforcement, links a separate test
  executable and checks one observed outcome. Require a positive test
  completion message or a terminating GCC violation from a specified line.
  Wrong site, ordinary assertion, unrelated crash, skip and no tests fail.
* Both modes require active markers. Use `--require path` for every marker
  in a file, or repeat `--require path:line` to select branches. Coverage is
  the union of selected translation units. A required inactive or unreferenced
  header fails even if another file has checks. Runtime evidence covers
  executed paths only.

See [the fixtures](../examples/) and [tests](../tests/) for executable checks.

## Try it

From this skill's directory, use Python 3.11+ and a local native GCC 16+
C++ driver with its matching libstdc++ and default handler. Select it with
`--cxx PATH` after the command or set `CXX` to one executable. The default
is `g++-16`. No Python dependencies or companion skill are needed.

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
