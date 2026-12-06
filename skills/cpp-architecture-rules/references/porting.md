# Porting a gate

Port faithfully first, prove equality, switch, and only then improve what
the rules read. Each step is its own change.

## Dialect traps

A regex written for another engine rarely means the same thing in Python
`re`. Translate with tests produced by the original engine, never by reading.

- **CMake** (`string(REGEX ...)`, `MATCHES`): `^` matches again at every
  search position in `MATCHALL`/`REPLACE`; `.` and `[^x]` match a newline; `$`
  matches only at the end of the input; `{` is a literal; a backslash inside
  `[...]` is a literal member; results that are lists split on `;`, which
  inflates counts and drops a trailing `;`. CMake's engine recurses once per
  repetition of a parenthesised group and can overflow the stack on long
  input: a gate that "passed" may have been one long literal from crashing.
- **grep/ERE**: line-at-a-time, so nothing spans a newline; `\b`, `\s` and
  character classes vary by implementation.

## Equality before the switch

1. Give each old rule a stable ID and keep its message byte-identical.
2. Run every contract case through both checkers and compare the *sets* of
   violations, not just the asserted message.
3. Run both over the scan roots of recent commits that changed the gate,
   exported with `git archive`; old trees break new rules heavily, which is
   the signal. Repeat with `--no-prefilter`.
4. List every intended difference with the check that recognises it; any
   other difference blocks the switch.
5. While both exist, a rule change lands in both. Keep that window short.

## After the switch

Move comment-sensitive rules to `code` or `bare` one family at a time,
recording what each move changes on the current tree, with contract cases for
a comment marker inside a string, an unterminated comment, a raw string and
digit separators.
