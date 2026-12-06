"""``python3 -m cpp_architecture_rules``: inspect the engine and its views.

``version`` prints the engine and interpreter versions as JSON. ``view FILE
--view NAME`` prints one view of a file, to see what a rule reads. ``rules
MODULE:FUNCTION`` lists the rule IDs a rule-set factory registers.
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

from . import ENGINE_VERSION, MINIMUM_PYTHON
from .rules import RULE_KINDS
from .tree import STANDARD_VIEWS, SourceFile


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python3 -m cpp_architecture_rules", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("version", help="engine, interpreter and rule kinds as JSON")
    view = commands.add_parser("view", help="print one view of a file")
    view.add_argument("file", type=Path)
    view.add_argument("--view", default="code", choices=STANDARD_VIEWS)
    rules = commands.add_parser("rules", help="list a rule-set factory's rule IDs")
    rules.add_argument("factory", help="module:function on sys.path, returning a RuleSet")
    arguments = parser.parse_args(argv)

    if arguments.command == "version":
        print(json.dumps({
            "engine": ENGINE_VERSION,
            "python": ".".join(map(str, sys.version_info[:3])),
            "minimum_python": ".".join(map(str, MINIMUM_PYTHON)),
            "rule_kinds": sorted(RULE_KINDS),
            "views": list(STANDARD_VIEWS),
        }, indent=2))
        return 0
    if arguments.command == "view":
        try:
            data = arguments.file.read_bytes()
        except OSError as error:
            print(f"cannot read {arguments.file}: {error.strerror}", file=sys.stderr)
            return 2
        text = SourceFile(arguments.file.as_posix(), data, {}).view(arguments.view)
        sys.stdout.write(text.encode("utf-8", errors="surrogateescape").decode("utf-8", errors="replace"))
        return 0
    module_name, _, function_name = arguments.factory.partition(":")
    ruleset = getattr(importlib.import_module(module_name), function_name)()
    for rule in ruleset.rules:
        print(f"{rule.id}\t{type(rule).__name__}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
