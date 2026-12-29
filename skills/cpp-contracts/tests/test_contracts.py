"""Offline marker and runner checks plus real GCC controls when selected."""
from pathlib import Path
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts/cpp_contracts.py"
sys.path.insert(0, str(SCRIPT.parent))
import gcc_setup
from gcc_backend import Incomplete, Site, command_flags, probe, split_flags, violation
from lexer import lex, strip
from markers import expose

GCC = os.environ.get("CPP_CONTRACTS_CXX") or shutil.which("g++-16")


class Markers(unittest.TestCase):
    def test_only_comment_openers_and_native_positions(self):
        inert = r'''auto x = u8R"end(
# 70 "other.hpp"
  //% pre(bad)
  /*% contract_assert(false); */
)end";
auto y = "a\"//% post(bad)";
char c = '/'; auto z = 1'000;
// prose //% pre(false)
/* //% post(false) */
// continued \
 //% contract_assert(false);
// %a is the locale's weekday
// %j (day of year)
// % of accepted items
'''
        actual = '''int f(int x)
\t// % pre(x > 0 &&
\t// %     x < 10)
\t/*% post(r : r >= 0) */;
void g(){ /*% contract_assert(')' != '('); */ }
'''
        output, sites = expose(inert + actual, Path("case.cpp"), cwd=Path.cwd())
        self.assertEqual(output[:len(inert)], inert)
        self.assertEqual(output[len(inert):],
                         actual.replace("// %", "    ").replace("/*%", "   ").replace("*/", "  "))
        self.assertEqual([s.kind for s in sites], ["pre", "post", "contract_assert"])
        self.assertEqual(sites[0].line, inert.count("\n") + 2)
        self.assertEqual(sites[0].column, 7)

    def test_block_multiline_crlf_and_utf8_columns(self):
        raw = '/*é*/ int f() /*% post(\r\n r: r > 0) */;\r\n'
        output, (site,) = expose(raw, Path("é.hpp"))
        self.assertEqual(output, raw.replace("/*%", "   ").replace("*/;", "  ;"))
        self.assertEqual(site.column, raw.encode().index(b"post") + 1)

    def test_gcc_line_maps_ignore_lookalike(self):
        data = '# 12 "inc/ok.hpp" 1\nR"say(\n# 4 "wrong.hpp"\n)say";\n//% pre(true)\n'
        _, (site,) = expose(data, Path("unit.cpp"), cwd=Path.cwd())
        self.assertEqual(site, Site(Path("inc/ok.hpp").resolve(), 15, 5, "pre"))

    def test_typos_splices_and_trailing_code(self):
        for bad in ("//%pree(x)", "//%% pre(x)", "//% post()", "//% contract_assert(x)",
                    "//% pre(a);", "//% pre(x) return 1;", "/*% post(x)", "//% pre(",
                    "//% pre(1 &&\n // 2)", "//% pre(1 && \\\n 2)", "#define A //% pre(x)",
                    "// % porst(x)", "/\\\n/ //% pre(false)",
                    "//% assert(x);", "//% pre(x) /* tail */"):
            with self.subTest(bad=bad), self.assertRaisesRegex(Incomplete, r"case.cpp:2:\d+:"):
                expose("int x;\n  " + bad, Path("case.cpp"))

    def test_compiler_flags_are_data(self):
        source = Path("some file.cpp").resolve()
        row = dict(directory=str(Path.cwd()), file=source.name,
                   command="g++ -std=c++20 -I'inc dir' -DCOUNT=4 -MD -MT foo -MF old.d "
                           "-o old.o -c 'some file.cpp'")
        _, flags = command_flags([row], source)
        self.assertEqual(split_flags(flags), (["-Iinc dir", "-DCOUNT=4"], []))
        for option in ("-fcontract-evaluation-semantic=ignore", "-fno-contracts", "@flags",
                       "-save-temps", "-std=c++20", "-ooutput", "-x", "-fmodules-ts", "&&"):
            with self.subTest(option=option), self.assertRaises(Incomplete):
                split_flags([option])
        for db in ([], [row, row]):
            with self.assertRaises(Incomplete):
                command_flags(db, source)

    def test_rejects_ignore_and_wrong_kind_site_or_exit(self):
        site = Site(Path("t.cpp").resolve(), 15, 3, "pre")
        report = ("contract violation in function int f(int) at t.cpp:15: a > 0\n"
                  "[assertion_kind: pre, semantic: enforce, mode: predicate_false, terminating: yes]\n")
        def observed(text, code=-signal.SIGABRT):
            return violation(subprocess.CompletedProcess([], code, "", text), [site], [Path.cwd()])
        self.assertEqual(observed(report), site)
        for text in ("assert failed", report.replace("pre,", "post,"), report.replace("15:", "1:"),
                     report.replace("enforce", "observe"), report * 2, report.replace("yes", "no")):
            self.assertIsNone(observed(text))
        for code in (0, 1, 77, -signal.SIGSEGV):
            self.assertIsNone(observed(report, code))

    def test_probe_rejects_accepted_negative(self):
        with tempfile.TemporaryDirectory() as tmp, patch("gcc_backend.execute") as execute:
            execute.return_value = subprocess.CompletedProcess([], 0, "", "")
            with self.assertRaisesRegex(Incomplete, "constant-evaluation"):
                probe(sys.executable, Path(tmp), False)

    def test_probe_rejects_ignored_runtime(self):
        ok = subprocess.CompletedProcess([], 0, "", "")
        bad = subprocess.CompletedProcess([], 1, "", "probe.cpp:11:3: error: contract condition is not constant")
        with tempfile.TemporaryDirectory() as tmp, patch("gcc_backend.execute", side_effect=[ok, bad, ok, ok]):
            with self.assertRaisesRegex(Incomplete, "missing enforced"):
                probe(sys.executable, Path(tmp), True)


class Setup(unittest.TestCase):
    """Use canned lookups, so no case depends on this machine's packages."""

    def suggest(self, answers, tools=()):
        def query(*command):
            return next((text for key, text in answers.items() if key in " ".join(command)), "")
        with (patch.object(gcc_setup, "query", side_effect=query),
              patch.object(gcc_setup.shutil, "which", side_effect=lambda name: dict(tools).get(name))):
            return gcc_setup.suggestion()

    def test_prefers_an_installed_gcc_and_rejects_clang(self):
        tools = {"g++-16": "tools/clang", "g++": "tools/gcc"}
        clang = "#define __GNUC__ 16\n#define __clang__ 1\n"
        text = self.suggest({"tools/clang": clang, "tools/gcc": "#define __GNUC__ 17\n"}, tools)
        self.assertIn("GCC 17 is already installed. Rerun with --cxx tools/gcc", text)
        self.assertIn("no GCC 16+ package", self.suggest({"tools/clang": clang}, tools))

    def test_offers_only_packages_that_are_new_enough(self):
        def brew(version):
            return self.suggest({"brew info": json.dumps({"formulae": [{"versions": {"stable": version}}]})},
                                {"brew": "brew"})
        self.assertIn("brew install gcc", brew("17.1.0"))
        self.assertIn("--cxx g++-17", brew("17.1.0"))
        self.assertIn("Ask the user", brew("16.2.0"))
        self.assertIn("no GCC 16+ package", brew("15.2.0"))
        self.assertIn("no GCC 16+ package", self.suggest({}, {"brew": "brew"}))
        def apt(candidate):
            return self.suggest({"apt-cache policy": f"g++-16:\n  Installed: (none)\n  Candidate: {candidate}\n"},
                                {"apt-cache": "apt-cache"})
        self.assertIn("sudo apt install g++-16", apt("16.1.0-1ubuntu1"))
        self.assertIn("no GCC 16+ package", apt("(none)"))

    def test_old_compiler_gets_a_suggestion_and_broken_new_one_does_not(self):
        failed = subprocess.CompletedProcess([], 1, "", "bad option")
        for major, expected in ((0, True), (15, True), (16, False)):
            with (tempfile.TemporaryDirectory() as tmp, patch("gcc_backend.execute", return_value=failed),
                  patch("gcc_backend.gcc_major", return_value=major),
                  patch("gcc_backend.suggestion", return_value="Setup: x")):
                with self.assertRaises(Incomplete) as caught:
                    probe(sys.executable, Path(tmp), False)
                self.assertEqual("Setup: x" in str(caught.exception), expected)


class Fixture(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="contracts test ")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        for file in (SKILL / "examples").iterdir():
            shutil.copy(file, self.root / file.name)

    def cli(self, *args, status=0):
        result = subprocess.run([sys.executable, "-B", SCRIPT, *args], text=True, capture_output=True,
                                cwd=self.root, env={**os.environ, "CXX": GCC or "g++-16"}, timeout=60)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout + result.stderr


class Portable(Fixture):
    def test_preview_install_and_missing_driver(self):
        source = self.root / "quota.hpp"
        before = source.read_bytes()
        self.assertIn("post(ok :", self.cli("show", "quota.hpp"))
        self.assertEqual(source.read_bytes(), before)
        missing = self.cli("probe", "--cxx", "./absent", status=2)
        self.assertIn("unavailable", missing)
        self.assertIn("Setup: ", missing)

    @unittest.skipUnless(shutil.which("clang-format"), "no clang-format")
    def test_formatter_preserves_all_markers(self):
        for style in ("LLVM", "Google"):
            for name in ("quota.hpp", "quota.cpp"):
                path = self.root / name
                result = subprocess.run(["clang-format", "-style=" + style, path],
                                        capture_output=True, text=True, check=True)
                kinds = lambda text: [s.kind for s in expose(text, path)[1]]
                self.assertEqual(kinds(path.read_text()), kinds(result.stdout))

    @unittest.skipUnless(shutil.which("c++"), "no baseline C++ compiler")
    def test_baseline_cpp20(self):
        for file in ("negative.cpp", "test.cpp", "quota.cpp"):
            subprocess.run(["c++", "-std=c++20", "-fsyntax-only", file], cwd=self.root, check=True)
        subprocess.run(["c++", "-std=c++20", "test.cpp", "quota.cpp", "-o", "plain"],
                       cwd=self.root, check=True)
        result = subprocess.run([self.root / "plain"], capture_output=True, text=True, check=True)
        self.assertIn("quota cases passed", result.stdout)

    @unittest.skipUnless(shutil.which("c++") and shutil.which("nm"), "requires c++ and nm")
    def test_cpp20_external_symbols(self):
        def symbols():
            subprocess.run(["c++", "-std=c++20", "-c", "quota.cpp", "-o", "quota.o"],
                           cwd=self.root, check=True)
            result = subprocess.run(["nm", "-g", "-P", "quota.o"], cwd=self.root,
                                    check=True, capture_output=True, text=True)
            return {tuple(line.split()[:2]) for line in result.stdout.splitlines() if line.strip()}

        annotated = symbols()
        self.assertTrue(any("reserve" in name and kind == "T" for name, kind in annotated))
        for name in ("quota.cpp", "quota.hpp"):
            path = self.root / name
            source = path.read_text()
            plain = strip(source, lex(source), literals=False)
            self.assertNotIn("//%", plain)
            self.assertNotIn("/*%", plain)
            path.write_text(plain)
        self.assertEqual(annotated, symbols())


@unittest.skipUnless(GCC, "select native GCC 16+ with CPP_CONTRACTS_CXX")
class Native(Fixture):
    def test_compile_only_and_original_locations(self):
        self.assertIn("enforced", self.cli("probe"))
        self.assertIn("4 active", self.cli("check", "--require", "quota.hpp", "quota.cpp"))
        error = self.cli("check", "negative.cpp", status=1)
        self.assertIn(f"{self.root}/quota.hpp:4:9:", error)
        self.assertIn("constant", error)
        path = self.root / "quota.hpp"
        path.write_text(path.read_text().replace("requested >= 0", "missing >= 0"))
        self.assertIn(f"{path}:12:13:", self.cli("check", "quota.cpp", status=1))

    def test_lexical_boundaries_through_gcc(self):
        path = self.root / "literal.cpp"
        path.write_bytes(b'const char* raw = R"x(\n//% pre(bad)\n)x";\n'
                         b'// marker example \\\n//% pre(bad)\n'
                         b'int f(int n) /*% pre(n > 0) */ {return n;}\r\n')
        self.assertIn("1 active", self.cli("check", path, "--require", f"{path}:6"))
        path.write_text("void f() //% contract_assert(true);\n{}\n")
        self.assertIn(f"{path}:1:", self.cli("check", path, status=1))

    def test_active_coverage_and_macro_context(self):
        (self.root / "choice.cpp").write_text(
            '#define VALID(n) ((n) > 3)\n#if USE\nint f(int n)\n //% pre(VALID(n))\n'
            '{return n;}\n#else\nint f(int n) /*% pre(n != 0) */ {return n;}\n#endif\n')
        self.assertIn("inactive", self.cli("check", "--require", "choice.cpp:4", "choice.cpp", status=2))
        self.cli("check", "--flag=-DUSE=1", "--require", "choice.cpp:4", "choice.cpp")
        self.assertIn("uncovered", self.cli("check", "--require", "quota.hpp", "choice.cpp", status=2))
        path = self.root / "empty.cpp"
        path.write_text('#if 0\n//% pre(false)\n#endif\nconst char* s = "//% pre(false)";\n')
        self.assertIn("no active", self.cli("check", path, status=2))
        path.write_text("#define DROP(...)\nint g() DROP( /*% pre(false) */ ) {return 1;}\n")
        self.assertIn("macro expansion", self.cli("check", path, status=2))
        path.write_text("#define pre(...)\nint g() /*% pre(false) */ {return 1;}\n")
        self.assertIn("shadows", self.cli("check", path, status=2))

    def test_incremental_compilation_database(self):
        (self.root / "independent.cpp").write_text("int other() {return 2;}\n")
        files = ["quota.cpp", "test.cpp", "independent.cpp"]
        db = [dict(directory=str(self.root), file=f, arguments=["g++", "-std=c++20", "-DOK",
                   "-c", f, "-o", "original.o", "-MMD", "-MF", "original.d"]) for f in files]
        (self.root / "compile_commands.json").write_text(json.dumps(db))
        for name in ("original.o", "original.d"):
            (self.root / name).write_text("untouched")
        with (self.root / files[0]).open("a") as out:
            out.write("\n#ifndef OK\n#error lost define\n#endif\n")
        args = ["check", "-p", ".", "--cache", "cache", *files]
        self.assertIn("0 cached", self.cli(*args))
        self.assertIn("3 cached", self.cli(*args))
        path = self.root / "quota.hpp"
        path.write_text(path.read_text().replace("capacity >= 0", "capacity > 0"))
        self.assertIn("1 cached", self.cli(*args))
        self.assertIn("0 cached", self.cli(*args, "--flag=-DOTHER=1"))
        for name in ("original.o", "original.d"):
            self.assertEqual((self.root / name).read_text(), "untouched")

    def test_active_site_does_not_establish_execution(self):
        # Only the extra two-argument case in this disposable runner reaches slots().
        path = self.root / "test.cpp"
        path.write_text(path.read_text().replace("    if (argc > 1)",
                                                 "    if (argc > 2) return slots(-argc);\n    if (argc > 1)"))
        args = ["run", "--cache", "cache", "quota.cpp", "test.cpp"]
        result = self.cli(*args, "--require", "quota.hpp:4", "--expect-output", "quota cases passed")
        self.assertIn("4 active", result)
        wrong = self.cli(*args, "--expect-violation", "quota.hpp:4", "--", "negative", status=1)
        self.assertIn("2 cached", wrong)
        self.assertIn("quota.hpp:11:9: unexpected pre violation", wrong)
        observed = self.cli(*args, "--expect-violation", "quota.hpp:4", "--", "negative", "slots")
        self.assertIn("2 cached", observed)
        self.assertIn("quota.hpp:4:9: observed enforced pre violation", observed)

    def test_runtime_regression_and_counterexamples(self):
        args = ["run", "--cache", "cache", "quota.cpp", "test.cpp"]
        good = ["--expect-output", "quota cases passed"]
        bad = ["--expect-violation", "quota.hpp:11", "--", "negative"]
        self.assertIn("0 cached", self.cli(*args, *good))
        self.assertIn("2 cached", self.cli(*args, *bad))
        self.assertIn("unexpected", self.cli(*args, *good, "--", "negative", status=1))
        self.assertIn("expected", self.cli(*args, "--expect-violation", "quota.hpp:11", status=1))
        # A one-off change breaks the assertion only for an executed boundary.
        path = self.root / "quota.cpp"
        path.write_text(path.read_text().replace("-= requested;", "-= requested + 1;"))
        self.cli("check", "quota.cpp")
        failure = self.cli(*args, *good, status=1)
        self.assertIn("1 cached", failure)
        self.assertIn("quota.cpp:9:9: unexpected contract_assert violation", failure)
        result = self.cli(*args, "--expect-violation", "quota.cpp:9")
        self.assertIn("2 cached", result)
        self.assertIn("contract_assert violation", result)
        path.write_text(path.read_text().replace("available >= 0", "available >= -1"))
        self.assertIn("post violation", self.cli(*args, "--expect-violation", "quota.hpp:13"))

    def test_runner_skip_unrelated_abort_and_empty_success(self):
        path = self.root / "test.cpp"
        path.write_text('#include "quota.hpp"\n#include <cstdlib>\n#include <cstdio>\n'
                        'int main(int argc, char**) {\n'
                        '  if (argc == 2) return 77;\n'
                        '  if (argc == 3) {std::fputs("assert failed", stderr); std::abort();}\n'
                        '  if (argc == 4) std::puts("[ SKIPPED ]");\n'
                        '}\n')
        args = ["run", "--cache", "cache", "test.cpp"]
        bad = ["--expect-violation", "quota.hpp:11", "--"]
        self.assertIn("skipped", self.cli(*args, *bad, "x", status=2))
        self.assertIn("assert failed", self.cli(*args, *bad, "x", "x", status=1))
        self.assertIn("missing", self.cli(*args, "--expect-output", "pass", status=2))
        self.assertIn("skipped", self.cli(*args, "--expect-output", "SKIPPED", "--", "a", "b", "c", status=2))


if __name__ == "__main__":
    unittest.main()
