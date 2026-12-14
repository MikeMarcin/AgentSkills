# Rule kinds and views

## Views

Every view reads CRLF as LF; invalid UTF-8 survives as escaped surrogates.

| View | Text |
|---|---|
| `raw` | The file as written. Comments and literals count. |
| `compact` | `raw` with each whitespace run turned into one space. |
| `code` | Comments replaced by one space (newlines kept). Literals stay. |
| `code_compact` | `code`, compacted. |
| `bare` | `code` with each string or character literal emptied to `""` or `''`. |
| `bare_compact` | `bare`, compacted. |

Choose by intent. A rule about what code *does* (calls, includes, types)
reads `bare` or `code`. A rule that pins exact text, or must catch a name even
in a comment, reads `raw`. Use a compact view when the pattern spells
whitespace-insensitive code such as `f(a, b);`. A rule set adds its own view
with `@rules.view("name")`; keep the builder linear.

The lexer: `//` and `/* */` comments (a backslash-newline continues a line
comment), an unterminated `/*` runs to the end of the file, quoted literals
with escapes and prefixes (`u8`, `u`, `U`, `L`) end at their line if
unterminated, raw strings end only at `)delimiter"`, and `'` inside a number
is a digit separator. No preprocessing.

## Kinds

Every rule takes `id`, `message`, and either `scope` (globs, `**` crosses
directories, each starting inside a scan root) or `path` (one named file).
Also: `exclude`, `view`, `requires` (literals that must all be in the view
before the pattern runs), `require_files` (an empty scope fails the run;
default on), `needs` (files without which the rule is skipped after one
"required file is missing" violation). A pattern is a regex string, a
compiled pattern or `Lit("text")`.

| Kind | Fails when | Message fields |
|---|---|---|
| `Forbid` | a file in scope, not in exact-path `allow`, matches | `path`, `match`, `pattern` |
| `EffectOwner` | a file other than exact-path `owners` matches the `effect` | + `effect`, `owners` |
| `Require` | a file in scope does not match | `path`, `pattern` |
| `Count` | non-overlapping matches differ from `expected` (int or `(low, high)`) | `path`, `count`, `expected` |
| `Exists` | `path` is missing (`present=True`) or present | `path` |
| `Sha256` | the file's exact bytes do not hash to `digest` | `path`, `actual`, `expected` |
| `OnlyFiles` | the matching files in scope differ from `expected` | `path`, `expected` |
| `CMakeRequire` | no `command(target ...)` invocation's arguments match | `path`, `command`, `target`, `invocations` |
| `CMakeForbid` | some invocation's arguments match | `path`, `command`, `target`, `match` |
| `Procedure` | its `function(context, rule)` yields a message | whatever it writes |

`OnlyFiles` also takes `missing_message`. CMake rules read invocations with
`#` comments removed and arguments unquoted, unexpanded and unsplit.
A `Procedure` reads only through `context` (`scope`, `read_view`, `exists`,
`source`) so files are still read once and unreadable files still fail.

## Outcomes

Each violation is printed when found, then the count. Exit 2 means the check
is incomplete and its silence proves nothing: an unreadable file, an exception
in a rule, an empty required scope, or fewer rules evaluated than registered.
