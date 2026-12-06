"""Command line for a consumer's gate: ``--root``, ``--gate``, ``--no-prefilter``.

A consumer's entry point builds its rule sets and calls :func:`main`::

    from cpp_architecture_rules import cli
    raise SystemExit(cli.main(sys.argv[1:], {"core": build_core_rules}))

Violations and failures go to standard error, one per line, as they are
found; the count comes last. Exit 0 pass, 1 violations, 2 usage or an
incomplete check.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import TextIO

from .engine import Result, RuleSet, run
from .tree import DiskTree, Tree


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # argparse exits 2 already; keep the prefix ours
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog}: error: {message}\n")


def check(
    ruleset: RuleSet,
    tree: Tree,
    *,
    prefilter: bool = True,
    stderr: TextIO | None = None,
) -> Result:
    """Run and report as the command line does."""
    err = stderr if stderr is not None else sys.stderr

    def say(line: str) -> None:
        err.write(line + "\n")

    return run(ruleset, tree, prefilter=prefilter, say=say)


def main(
    argv: Sequence[str],
    gates: Mapping[str, Callable[[], RuleSet]],
    *,
    prog: str | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    out = stdout if stdout is not None else sys.stdout
    err = stderr if stderr is not None else sys.stderr
    parser = _Parser(prog=prog, description="Check architecture rules over a source tree.")
    parser.add_argument("--root", type=Path, required=True, help="repository root to check")
    parser.add_argument("--gate", required=True, choices=sorted(gates), help="which rule set to run")
    parser.add_argument("--no-prefilter", action="store_true", help="run every pattern on every file in scope")
    parser.add_argument("--list-rules", action="store_true", help="print the gate's rule IDs and exit")
    arguments = parser.parse_args(list(argv))

    ruleset = gates[arguments.gate]()
    if arguments.list_rules:
        for rule in ruleset.rules:
            out.write(f"{rule.id}\t{type(rule).__name__}\n")
        return 0
    root = arguments.root
    if not root.is_dir():
        err.write(f"{parser.prog}: error: --root is not a directory: {root}\n")
        return 2
    result = check(ruleset, DiskTree(root, ruleset.scan_roots), prefilter=not arguments.no_prefilter, stderr=err)
    return result.exit_code
