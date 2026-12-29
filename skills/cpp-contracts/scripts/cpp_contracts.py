#!/usr/bin/env python3
"""Preview structured C++ comments or check focused translation units with GCC."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

from gcc_backend import (FLAGS, Failure, command_flags, compile_step, compile_unit,
                         execute, probe, violation)
from markers import Incomplete, expose


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    show = commands.add_parser("show", help="write native source to stdout without compiling")
    show.add_argument("file", type=Path)
    for mode, help_text in (("probe", "verify GCC and enforcement"),
                            ("check", "compile only, including required constant evaluation"),
                            ("run", "build and run one focused test")):
        cmd = commands.add_parser(mode, help=help_text)
        cmd.add_argument("--cxx", default=os.environ.get("CXX", "g++-16"), help="GCC 16+ driver")
        if mode == "probe":
            continue
        cmd.add_argument("-p", "--database", type=Path, help="compile_commands.json or its directory")
        cmd.add_argument("--require", action="append", default=[], metavar="FILE[:LINE]",
                         help="require every marker here in the active configuration (repeatable)")
        cmd.add_argument("--cache", type=Path, help="private directory for incremental checks and objects")
        cmd.add_argument("--flag", action="append", default=[], help="extra build context, e.g. --flag=-Iinclude")
        cmd.add_argument("units", nargs="+", type=Path, help="selected .cpp files, including header users")
        if mode == "run":
            cmd.epilog = "Append test executable arguments after --"
            cmd.add_argument("--link-arg", action="append", default=[], help="library file, -L, -l or -pthread")
            cmd.add_argument("--timeout", type=float, default=30, help="test timeout in seconds")
            expect = cmd.add_mutually_exclusive_group(required=True)
            expect.add_argument("--expect-output", metavar="TEXT", help="positive test completion message")
            expect.add_argument("--expect-violation", metavar="FILE:LINE", help="expected terminating GCC check")
    test_args = []
    if argv[:1] == ["run"] and "--" in argv:
        i = argv.index("--")
        test_args, argv = argv[i+1:], argv[:i]
    return parser.parse_args(argv), test_args


def read_markers(file):
    return expose(file.read_bytes().decode(), file)


def required(spec, single=False):
    name, sep, number = spec.rpartition(":")
    line = int(number) if sep and number.isdecimal() else None
    path = Path(name if line is not None else spec).resolve()
    sites = {s for s in read_markers(path)[1] if line is None or s.line == line}
    if single and (line is None or len(sites) != 1):
        raise Incomplete(f"{spec}: expected FILE:LINE with exactly one contract")
    if not sites:
        raise Incomplete(f"{spec}: no contract marker")
    return sites


def run_test(args, test_args, driver, work, objects, sites, directories, expected):
    for arg in args.link_arg:
        if not (arg.startswith(("-l", "-L")) or arg == "-pthread" or
                (not arg.startswith("-") and Path(arg).suffix in (".a", ".so", ".dylib") and Path(arg).is_file())):
            raise Incomplete(f"unsupported library argument {arg!r}")
    binary = work / "test"
    compile_step([driver, *FLAGS, *objects, *args.link_arg, "-o", binary])
    result = execute([binary, *test_args], timeout=args.timeout)
    output = (result.stdout + "\n" + result.stderr).strip()
    found = violation(result, sites, directories)
    if result.returncode == 77 or re.search(
        r"\[\s*SKIPPED\s*\]|(?:^|\s)0 tests? (?:from|ran)|no tests (?:found|were run)", output, re.I
    ):
        raise Incomplete("test skipped or selected no cases")
    if expected and found == expected:
        print(f"{found}: observed enforced {found.kind} violation")
        return
    if found:
        raise Failure(f"{found}: unexpected {found.kind} violation\n{result.stderr.strip()}")
    if expected:
        raise Failure(f"{expected}: expected an enforced violation, got exit {result.returncode}\n{output}")
    if result.returncode or "contract violation in function" in output:
        raise Failure(f"test failed (exit {result.returncode})\n{output}")
    if not args.expect_output.strip() or args.expect_output not in output:
        raise Incomplete(f"missing test completion message {args.expect_output!r}\n{output}")
    print(output)


def main(argv):
    args, test_args = arguments(argv)
    if args.mode == "show":
        native, sites = read_markers(args.file)
        if not sites:
            raise Incomplete(f"{args.file}: no contract marker")
        sys.stdout.buffer.write(native.encode())
        return

    if args.mode in ("probe", "run") and os.name == "posix":
        # Expected aborts must not leave core files in the caller's directory.
        import resource
        resource.setrlimit(resource.RLIMIT_CORE, (0, resource.getrlimit(resource.RLIMIT_CORE)[1]))

    cache = getattr(args, "cache", None)
    if cache:
        cache = cache.resolve()
        cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cpp-contracts-", dir=cache) as tmp:
        work = Path(tmp).resolve()
        driver = probe(args.cxx, work, args.mode != "check")
        if args.mode == "probe":
            version = compile_step([driver, "--version"]).splitlines()[0]
            print(f"{version}: positive, constexpr rejection and enforced pre/post/assert verified")
            return

        db = None
        if args.database:
            path = args.database
            if path.is_dir():
                path /= "compile_commands.json"
            db = json.loads(path.read_text())
            if not isinstance(db, list):
                raise Incomplete(f"{path}: expected a compilation database")
        expected = None
        needed = set()
        for spec in args.require:
            needed.update(required(spec))
        if args.mode == "run" and args.expect_violation is not None:
            expected, = required(args.expect_violation, single=True)
            needed.add(expected)

        objects, sites, directories = [], set(), set()
        hits = 0
        for source in args.units:
            source = source.resolve(strict=True)
            if source.suffix not in (".cpp", ".cc", ".cxx", ".C", ".c++"):
                raise Incomplete(f"{source}: select a C++ translation unit, use --require for headers")
            cwd, flags = command_flags(db, source)
            active, obj, hit = compile_unit(driver, source, cwd, flags + args.flag,
                                            work, cache or work, args.mode == "run")
            directories.add(cwd)
            sites.update(active)
            objects.append(obj)
            hits += hit
        if missing := needed - sites:
            raise Incomplete("inactive or uncovered contract: " + ", ".join(sorted(map(str, missing))))
        if not sites:
            raise Incomplete("no active contract markers in selected translation units")
        print(f"{len(sites)} active contract(s), {len(objects)} unit(s), {hits} cached", flush=True)
        if args.mode == "run":
            run_test(args, test_args, driver, work, objects, sites, directories, expected)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Failure as exc:
        print(str(exc).rstrip(), file=sys.stderr)
        sys.exit(1)
    except (Incomplete, OSError, ValueError, subprocess.TimeoutExpired, KeyError, TypeError) as exc:
        print(f"cpp-contracts: {exc or 'incomplete compile command'}", file=sys.stderr)
        sys.exit(2)
