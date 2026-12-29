---
name: cpp-contracts
description: Write C++26 contracts as structured C++20 comments and check them with GCC against focused translation units and regression tests.
---

# C++ contracts

Read the public declaration, a caller and its tests. Start with one promise
from the spec and one input that could disprove it. Use a precondition for
caller obligations, a postcondition for guarantees on normal return and
`contract_assert` for a local invariant. Keep predicates cheap, safe to
evaluate and free of side effects. Keep recoverable errors reachable. If a
refused transfer returns false and leaves ownership with the caller, test
both facts. Requiring a successful transfer would change the API.

Write native syntax in its real position. Put the promise on the first
declaration. Keep the declaration semicolon outside the comment.

```cpp
int remaining(int capacity, int used)
    //% pre(used >= 0 && used <= capacity)
    /*% post(result : result >= 0) */;

// Inside a function
//% contract_assert(index < size);
```

Use Python 3.11+ and this skill's `scripts/cpp_contracts.py`. Read
[the checker guide](references/checker.md) for project commands, syntax
limits and how to distinguish evidence from skips.

1. Run `probe` before writing contracts. If GCC 16+ is missing, it prints a
   `Setup:` suggestion for this machine. Tell the user what it would install
   and offer to run it. Install only with their agreement, then probe again.
   If they decline, you can still write markers and use `show`. Report those
   contracts as unchecked.
2. Preview with `show FILE`. Keep the ordinary C++20 build and tests
   passing. Never redirect the preview onto its input.
3. During implementation, `check` the changed units and header users with
   real build flags. Require the affected sites. This checks formation and
   required constant evaluation. It cannot establish general correctness.
4. For a regression, reduce the failing input, run the existing test with
   enforcement and confirm the precise failure before fixing it. Repeat
   the same case after the fix and keep a passing boundary and the old
   failure in the test suite. For intentional misuse require an exact
   violation. Report the compiler, configuration, active sites, tests
   actually executed and any unverified paths.
