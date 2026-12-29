"""Run GCC, never a local contract evaluator. All build products are private."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess

from gcc_setup import MINIMUM, gcc_major, suggestion
from markers import Incomplete, Site, expose, verify_expansion

FLAGS = ("-std=c++26", "-fcontracts", "-fcontract-evaluation-semantic=enforce",
         "-fdiagnostics-color=never", "-fdiagnostics-column-unit=byte", "-fmax-errors=3")
PROBE = """\
#if defined(__clang__) || __GNUC__ < 16 || __cpp_contracts < 202502L
#error GCC 16+ with C++26 contracts is required
#endif
int verify(int n)
  pre(n > 0)
  post(result : result < 3)
{
  contract_assert(n != 2);
  return n;
}
constexpr int positive(int n) pre(n > 0) { return n; }
constexpr int good = positive(1);
int main(int argc, char**) { return verify(argc - 1) == 1 ? 0 : 1; }
"""
REPORT = re.compile(
    r"contract violation in function [^\n]*? at ([^\n]+?):(\d+): [^\n]*\n"
    r"\[assertion_kind: (pre|post|assert), semantic: enforce, mode: predicate_false, terminating: yes\]",
)


class Failure(Exception):
    """A compiler diagnostic or a failed test."""


def execute(command, *, cwd=None, timeout=120):
    env = dict(os.environ, LC_ALL="C")
    for name in ("DEPENDENCIES_OUTPUT", "SUNPRO_DEPENDENCIES"):
        env.pop(name, None)
    return subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="surrogateescape", timeout=timeout, env=env)


def compile_step(command, cwd=None):
    result = execute(command, cwd=cwd)
    if result.returncode:
        diagnostic = result.stderr.strip() or f"compiler exited {result.returncode}"
        if result.returncode < 0 or "internal compiler error" in diagnostic:
            raise Incomplete(diagnostic)
        raise Failure(diagnostic)
    return result.stdout


def violation(result, sites, directories):
    """Only an unambiguous terminating GCC report can witness a negative case."""
    reports = REPORT.findall(result.stderr)
    if result.returncode != -signal.SIGABRT or len(reports) != 1:
        return None
    path, line, label = reports[0]
    files = {(d / path).resolve() for d in directories}
    kind = "contract_assert" if label == "assert" else label
    matches = [s for s in sites if s.file in files and s.line == int(line) and s.kind == kind]
    return matches[0] if len(matches) == 1 else None


def probe(compiler, work, runtime):
    driver = shutil.which(compiler)
    if not driver:
        raise Incomplete(f"{compiler} unavailable, select GCC 16+ with --cxx\n{suggestion()}")
    driver = os.path.abspath(driver)
    source, binary = work / "probe.cpp", work / "probe"
    source.write_text(PROBE)
    base = [driver, *FLAGS, source]
    valid = execute(base + (["-o", binary] if runtime else ["-fsyntax-only"]))
    if valid.returncode:
        # A new enough GCC that fails here is broken. Another copy would not help.
        setup = "" if gcc_major(driver) >= MINIMUM else "\n" + suggestion()
        raise Incomplete(f"need GCC 16+ with native contracts: {valid.stderr.strip()}{setup}")
    source.write_text(PROBE + "constexpr int bad = positive(0);\n")
    bad = execute([*base, "-fsyntax-only"])
    if bad.returncode != 1 or not re.search(r":11:\d+: error: contract .*constant", bad.stderr):
        raise Incomplete("GCC did not diagnose the required constant-evaluation violation")
    if runtime:
        source.write_text(PROBE)
        if execute([binary, "ok"], cwd=work).returncode:
            raise Incomplete("valid GCC runtime probe failed")
        for count, line, kind in ((0, 5, "pre"), (2, 8, "contract_assert"), (3, 6, "post")):
            result = execute([binary] + ["x"] * count, cwd=work)
            site = Site(source, line, 3, kind)
            if not violation(result, [site], [work]):
                raise Incomplete(f"missing enforced GCC {kind} failure: {result.stderr.strip()}")
    return driver


def argument_value(args, option):
    value = next(args, None)
    if not value or value.startswith(("@", "-")):
        raise Incomplete(f"expected an argument after {option}")
    return value


def command_flags(database, source):
    """Read one unambiguous GCC compilation record. Never execute its command."""
    if database is None:
        return Path.cwd(), []
    matches = [row for row in database if (Path(row["directory"]) / row["file"]).resolve() == source]
    if len(matches) != 1:
        raise Incomplete(f"{source}: expected one compile command, found {len(matches)}")
    row = matches[0]
    cwd = Path(row["directory"]).resolve()
    argv = row["arguments"] if "arguments" in row else shlex.split(row["command"])
    if not isinstance(argv, list) or not all(isinstance(arg, str) for arg in argv):
        raise Incomplete(f"{source}: malformed compiler argument list")
    if not argv or not re.fullmatch(r"(?:[\w.-]+-)?(?:g\+\+|c\+\+|gcc)(?:-[\d.]+)?", Path(argv[0]).name):
        raise Incomplete(f"{source}: need a plain GCC compilation database")
    result, inputs = [], 0
    args = iter(argv[1:])
    for arg in args:
        if arg in ("-o", "-MF", "-MT", "-MQ"):
            argument_value(args, arg)
        elif arg in ("-c", "-MD", "-MMD", "-MP") or arg.startswith("-std="):
            continue
        elif arg in PAIRED:
            result.extend([arg, argument_value(args, arg)])
        elif not arg.startswith("-") and (cwd / arg).resolve() == source:
            inputs += 1
        else:
            result.append(arg)
    if inputs != 1:
        raise Incomplete(f"{source}: compile command must name its source once")
    return cwd, result


PAIRED = ("-I", "-D", "-U", "-isystem", "-iquote", "-include", "-isysroot", "--sysroot", "-arch")
PREPROCESS = ("-I", "-D", "-U", "-isystem", "-iquote", "-include")
CODEGEN = re.compile(
    r"-(?:g[\w.-]*|O(?:[0-3gsz]|fast)?|pthread|W(?![apl],)[\w=+.-]+|w|pedantic(?:-errors)?|"
    r"m[\w=+.-]+|f(?:no-)?(?:exceptions|rtti|PIC|pic|PIE|pie|omit-frame-pointer|signed-char|"
    r"unsigned-char|visibility=[\w-]+|visibility-inlines-hidden|strict-aliasing|wrapv|fast-math))"
)


def split_flags(flags):
    """Allow ordinary build context, reject output controls, PCH, modules and overrides."""
    if any(arg.startswith(("@", "-include-pch")) for arg in flags):
        raise Incomplete("response files and precompiled headers are unsupported")
    pp, common = [], []
    args = iter(flags)
    for arg in args:
        if arg in PAIRED:
            (pp if arg in PREPROCESS else common).extend([arg, argument_value(args, arg)])
        elif arg.startswith(PREPROCESS):
            pp.append(arg)
        elif arg.startswith("--sysroot=") or CODEGEN.fullmatch(arg):
            common.append(arg)
        else:
            raise Incomplete(f"unsupported project flag {arg!r}")
    return pp, common


def compile_unit(driver, source, cwd, flags, work, cache, runtime):
    pp, common = split_flags(flags)
    command = [driver, *common, *FLAGS]
    # Resolve includes and conditionals in the real tree. GCC retains line maps,
    # macro definitions and the unexpanded C++ text including its comments.
    raw = compile_step([*command, *pp, "-E", "-fdirectives-only", source], cwd)
    stamp = Path(driver).stat()
    # Key both the discovered include closure and the transformation. Recheck
    # coverage on hits. No binary execution result is ever cached.
    key = (command, pp, str(cwd), str(source), stamp.st_mtime_ns, stamp.st_size)
    digest = hashlib.sha256(json.dumps(key).encode())
    for script in ("gcc_backend.py", "markers.py", "lexer.py"):
        digest.update(Path(__file__).with_name(script).read_bytes())
    digest.update(raw.encode(errors="surrogateescape"))
    base = cache / digest.hexdigest()
    product = base.with_suffix(".o")
    record = base.with_suffix(".run.json" if runtime else ".check.json")
    if record.is_file() and (not runtime or product.is_file()):
        saved = json.loads(record.read_text())
        return [Site(Path(p), *fields) for p, *fields in saved], product, True

    native, sites = expose(raw, source, cwd=cwd)
    unit, output = work / "unit.ii", work / "unit.o"
    unit.write_bytes(native.encode(errors="surrogateescape"))
    replay = [*command, "-fdirectives-only", "-fpreprocessed"]
    if sites:
        expanded = compile_step([*replay, "-E", "-x", "c++", unit], cwd)
        verify_expansion(expanded, source, cwd, sites)
    action = ["-c", "-o", output] if runtime else ["-fsyntax-only"]
    compile_step([*replay, unit, *action], cwd)
    if runtime:
        output.replace(product)
    if not re.search(r"__(?:TIME|DATE|TIMESTAMP)__", raw):
        saved = [(str(s.file), s.line, s.column, s.kind) for s in sites]
        temp = work / "sites.json"
        temp.write_text(json.dumps(saved))
        temp.replace(record)
    return sites, product, False
