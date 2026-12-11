"""Self-tests for cpp-architecture-rules. Standard library only; none skips.

The engine refuses Python older than 3.13, so these tests need 3.13 or newer;
the repository test runner finds such an interpreter or fails.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path, PurePosixPath
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
CORPUS = HERE / "corpus"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(HERE))

import cpp_architecture_rules  # noqa: E402
import sample_rules  # noqa: E402
from cpp_architecture_rules import cmake_text, lexer  # noqa: E402
from cpp_architecture_rules.engine import Context, RuleSet, RuleSetError, run  # noqa: E402
from cpp_architecture_rules.harness import Coverage, run_check, timing_sweep  # noqa: E402
from cpp_architecture_rules.rules import Count, Forbid, Lit, Procedure, Require, Sha256  # noqa: E402
from cpp_architecture_rules.tree import MemoryTree, SourceFile  # noqa: E402

# Per-input limit for hostile inputs. Generous for a slow CI host; a
# backtracking or quadratic scan of these inputs takes minutes, not seconds.
HOSTILE_LIMIT_SECONDS = 5.0


def corpus_files() -> dict[str, bytes]:
    files = {}
    for path in sorted(CORPUS.rglob("*")):
        if path.is_file() and path.name != ".gitattributes":
            files[path.relative_to(CORPUS).as_posix()] = path.read_bytes()
    return files


def kinds(text: str) -> list[tuple[str, str]]:
    return [(segment.kind, text[segment.start : segment.end]) for segment in lexer.lex(text)]


def view(text: str, name: str) -> str:
    return SourceFile("x.cpp", text.encode("utf-8"), {}).view(name)


class LexerTests(unittest.TestCase):
    def test_segments_cover_the_input_exactly(self):
        text = 'a /* b */ c // d\n"e" \'f\' R"x(g)x" 1\'000 /* open'
        segments = lexer.lex(text)
        self.assertEqual("".join(text[s.start : s.end] for s in segments), text)
        self.assertEqual(segments[0].start, 0)
        for previous, current in zip(segments, segments[1:]):
            self.assertEqual(previous.end, current.start)

    def test_comment_markers_inside_strings_are_string_text(self):
        text = 'auto a = "/* not a comment"; auto b = "// nor this"; x(); // real\n'
        self.assertEqual(
            [kind for kind, _ in kinds(text)],
            ["code", "string", "code", "string", "code", "line_comment", "code"],
        )
        self.assertIn("x();", view(text, "code"))
        self.assertNotIn("real", view(text, "code"))

    def test_string_markers_inside_comments_are_comment_text(self):
        text = '/* "quoted */ int a; // it\'s fine\nint b;'
        self.assertEqual(view(text, "code"), "  int a;  \nint b;")

    def test_unterminated_block_comment_runs_to_the_end(self):
        text = "int a; /* never closed\nint b;"
        segments = lexer.lex(text)
        self.assertEqual(segments[-1].kind, lexer.BLOCK_COMMENT)
        self.assertFalse(segments[-1].terminated)
        self.assertEqual(view(text, "code"), "int a;  \n")

    def test_unterminated_string_ends_at_its_line(self):
        text = 'auto s = "open\nint b;'
        segments = lexer.lex(text)
        self.assertEqual((segments[1].kind, segments[1].terminated), (lexer.STRING, False))
        self.assertEqual(view(text, "bare"), 'auto s = ""\nint b;')

    def test_escapes_and_line_splices(self):
        text = 'a("x\\"y"); b(\'\\\'\'); c("one \\\ntwo"); // spliced \\\nstill comment\nd();'
        self.assertEqual(view(text, "bare"), 'a(""); b(\'\'); c(""\n);  \n\nd();')

    def test_raw_strings_end_only_at_their_delimiter(self):
        text = 'auto r = R"sql(a )" b " /* c */ // d)sql"; auto u = u8R"(x)"; int z;'
        self.assertEqual(
            [kind for kind, _ in kinds(text)],
            ["code", "raw_string", "code", "raw_string", "code"],
        )
        self.assertEqual(view(text, "bare"), 'auto r = ""; auto u = ""; int z;')

    def test_identifier_ending_in_r_is_not_a_raw_prefix(self):
        text = 'FOOR"(x)" "y)"'
        self.assertEqual([kind for kind, _ in kinds(text)], ["code", "string", "code", "string"])

    def test_digit_separators_are_not_character_literals(self):
        text = "int a = 1'000'000; double b = 0x1'F; auto c = .5'0; char d = 'x'; auto e = u8'y';"
        literal_kinds = [(kind, value) for kind, value in kinds(text) if kind != "code"]
        self.assertEqual(literal_kinds, [("char", "'x'"), ("char", "u8'y'")])

    def test_crlf_reads_as_lf_and_lone_cr_survives(self):
        source = SourceFile("x.cpp", b"a;\r\n// c\r\nb;\rc;", {})
        self.assertEqual(source.view("raw"), "a;\n// c\nb;\rc;")
        self.assertEqual(source.view("code"), "a;\n \nb;\rc;")

    def test_invalid_utf8_and_nul_do_not_raise(self):
        source = SourceFile("x.cpp", b'int a; // \xff\xfe\n"\x00\xc3"; int b;', {})
        self.assertEqual(source.view("bare_compact"), 'int a; ""; int b;')

    def test_compact_collapses_every_whitespace_run(self):
        self.assertEqual(lexer.compact("a \t\n\n b\r\fc  "), "a b c ")

    def test_lexer_holds_no_regular_expression(self):
        source = (SCRIPTS / "cpp_architecture_rules" / "lexer.py").read_text(encoding="utf-8")
        self.assertNotIn("import re", source)
        self.assertNotIn("from re", source)


class HostileInputTests(unittest.TestCase):
    """AC04 shapes: each finishes under a fixed per-input limit, with every view."""

    INPUTS = {
        "400,000-character comment span": "int a;\n/*" + "x" * 400_000 + "*/\nint b;\n",
        "1 MB one-line string literal": 'auto s = "' + "a\\\"" * 350_000 + '";\n',
        "1 MB one-line unterminated literal": 'auto s = "' + "\\\\" * 524_288,
        "unterminated comment": "int a; /*" + "y\n" * 200_000,
        "raw strings with delimiters": ('R"delim(' + ")delim )deli\")" * 50_000 + ')delim";\n') * 2,
        "lone CR": "int a;\r" * 150_000,
        "NUL": "\x00" * 500_000 + '"\x00"',
        "digit separators": "int a = 1" + "'0" * 300_000 + ";",
        "quotes and slashes": "'/\"" * 200_000,
    }

    def test_each_input_finishes_under_the_limit(self):
        rules = RuleSet("hostile", ("src",))
        rules.add(Forbid(id="h.forbid", scope=("src/**",), view="bare_compact", pattern=r"\bfork\s*\(", message="{path}"))
        rules.add(Require(id="h.require", scope=("src/**",), view="code", pattern=Lit("int"), message="{path}"))
        for name, text in self.INPUTS.items():
            for data in (text.encode("utf-8", errors="surrogateescape"), b"\xff\xfe" + text.encode("utf-8")):
                with self.subTest(name):
                    started = time.perf_counter()
                    outcome = run_check(rules, {"src/a.cpp": data})
                    for name_ in ("raw", "compact", "code", "code_compact", "bare", "bare_compact"):
                        SourceFile("src/a.cpp", data, {}).view(name_)
                    elapsed = time.perf_counter() - started
                    self.assertLess(elapsed, HOSTILE_LIMIT_SECONDS, f"{name} took {elapsed:.2f}s")
                    self.assertIn(outcome.returncode, (0, 1))

    def test_timing_sweep_accepts_linear_and_rejects_catastrophic_patterns(self):
        timing_sweep(r"#[ \t]*include[ \t]*[<\"]Q", lambda n: "#include " * (n // 9))
        with self.assertRaises(AssertionError):
            timing_sweep(r"(a+)+$", lambda n: "a" * n + "b", sizes=(16, 19, 22), limit_seconds=2.0)


class RuleKindTests(unittest.TestCase):
    def test_sample_corpus_passes(self):
        outcome = run_check(sample_rules.build, corpus_files())
        self.assertEqual(outcome.stderr, "sample: 0 violations\n")
        self.assertEqual(outcome.returncode, 0)
        self.assertEqual(outcome.result.evaluated, outcome.result.registered)

    def fire(self, edit) -> tuple[int, str, set[str]]:
        files = corpus_files()
        edit(files)
        outcome = run_check(sample_rules.build, files, coverage=self.coverage)
        return outcome.returncode, outcome.stderr, outcome.result.fired

    @classmethod
    def setUpClass(cls):
        cls.coverage = Coverage()

    def test_every_kind_fires_on_its_own_breakage(self):
        runner = sample_rules.RUNNER
        cases = {
            "process.owner": lambda f: f.__setitem__("src/ui/src/start.cpp", b"void f() { QProcess p; }\n"),
            "core.no-qt-include": lambda f: f.__setitem__("src/core/src/bad.cpp", b"#  include <QString>\n"),
            "ui.no-raw-process-name": lambda f: f.__setitem__("src/ui/src/start.cpp", b"// QProcess::start\n"),
            "runner.merged-channels": lambda f: f.__setitem__(runner, f[runner].replace(b"setProcessChannelMode", b"setReadChannel")),
            "runner.one-process": lambda f: f.__setitem__(runner, f[runner] + b"void g() { QProcess process; }\n"),
            "core.cmake-exists": lambda f: f.pop("src/core/CMakeLists.txt"),
            "core.pinned-header": lambda f: f.__setitem__(sample_rules.PINNED, f[sample_rules.PINNED].replace(b"\n", b"\r\n")),
            "host.waiters": lambda f: f.__setitem__(runner, f[runner].replace(b"waitForFinished", b"waitForStarted")),
            "host.links-qt-core": lambda f: f.__setitem__("src/host/CMakeLists.txt", b"target_link_libraries(demo_host PRIVATE demo_core)\n"),
            "core.links-no-qt": lambda f: f.__setitem__("src/core/CMakeLists.txt", b"target_link_libraries(demo_core PUBLIC Qt6::Gui)\n"),
            "headers.pragma-once": lambda f: f.__setitem__("src/ui/src/window.hpp", b"// #pragma once\nint x;\n"),
            "host.declared-links": lambda f: f.__setitem__("src/host/CMakeLists.txt", b"target_link_libraries(demo_host PRIVATE Qt6::Core Qt6::Network)\n"),
        }
        for rule_id, edit in cases.items():
            with self.subTest(rule_id):
                code, stderr, fired = self.fire(edit)
                self.assertEqual(code, 1, stderr)
                self.assertIn(rule_id, fired, stderr)
        exemptions = {}
        self.assertEqual(self.coverage.uncovered(sample_rules.build(), exemptions), [])

    def test_messages_name_the_cause(self):
        files = corpus_files()
        files["src/ui/src/start.cpp"] = b"void f() { QProcess p; }\n"
        outcome = run_check(sample_rules.build, files)
        self.assertIn(
            "QProcess ownership violation in src/ui/src/start.cpp; only "
            "src/host/src/process_runner.cpp, src/host/src/process_runner.hpp may use it\n",
            outcome.stderr,
        )
        self.assertTrue(outcome.stderr.endswith("sample: 1 violation\n"))

    def test_hash_rule_reads_raw_bytes_and_text_rules_read_crlf_as_lf(self):
        files = corpus_files()
        runner = sample_rules.RUNNER
        files[runner] = files[runner].replace(b"\n", b"\r\n")
        self.assertEqual(run_check(sample_rules.build, files).returncode, 0)
        files[sample_rules.PINNED] = files[sample_rules.PINNED].replace(b"\n", b"\r\n")
        outcome = run_check(sample_rules.build, files)
        self.assertEqual(outcome.result.fired, {"core.pinned-header"})

    def test_prefilter_never_changes_the_result(self):
        files = corpus_files()
        files["src/ui/src/start.cpp"] = b"void f() { QProcess p; }\n#include <QWidget>\n"
        files["src/core/src/bad.cpp"] = b"#include <QString>\n"
        on = run_check(sample_rules.build, files, prefilter=True)
        off = run_check(sample_rules.build, files, prefilter=False)
        self.assertEqual((on.returncode, on.stderr), (off.returncode, off.stderr))

    def test_coverage_names_unfired_and_unknown_rules(self):
        coverage = Coverage()
        problems = coverage.uncovered(sample_rules.build(), {"process.owner": "fixture", "gone": "x", "core.cmake-exists": " "})
        self.assertIn("exemption names unknown rule gone", problems)
        self.assertIn("rule core.cmake-exists is fired by no contract case and has no exemption", problems)
        self.assertNotIn("rule process.owner is fired by no contract case and has no exemption", problems)


class FailClosedTests(unittest.TestCase):
    def ruleset(self) -> RuleSet:
        rules = RuleSet("strict", ("src",))
        rules.add(Forbid(id="a.forbid", scope=("src/**/*.cpp",), pattern=Lit("fork("), message="fork in {path}"))
        return rules

    def test_violations_are_said_when_found_then_counted(self):
        rules = self.ruleset()
        rules.add(Require(id="b.require", path="src/a.cpp", pattern=Lit("ok"), message="{path} lacks ok"))
        outcome = run_check(rules, {"src/a.cpp": "fork();", "src/b.cpp": "fork();"})
        self.assertEqual(
            outcome.stderr,
            "fork in src/a.cpp\nfork in src/b.cpp\nsrc/a.cpp lacks ok\nstrict: 3 violations\n",
        )
        self.assertEqual(outcome.returncode, 1)

    def test_unreadable_file_fails_the_run(self):
        outcome = run_check(self.ruleset(), {"src/a.cpp": PermissionError(13, "Permission denied"), "src/b.cpp": "fork();"})
        self.assertEqual(outcome.returncode, 2)
        self.assertIn("strict: check incomplete: cannot read src/a.cpp: Permission denied\n", outcome.stderr)
        self.assertIn("fork in src/b.cpp\n", outcome.stderr)

    def test_exception_inside_a_rule_fails_the_run(self):
        rules = self.ruleset()

        def broken(context, rule):
            yield from ()
            raise RuntimeError("boom")

        rules.add(Procedure(id="c.broken", function=broken))
        outcome = run_check(rules, {"src/a.cpp": "int a;"})
        self.assertEqual(outcome.returncode, 2)
        self.assertIn("rule c.broken raised RuntimeError: boom", outcome.stderr)

    def test_empty_required_scope_fails_the_run(self):
        outcome = run_check(self.ruleset(), {"src/a.hpp": "int a;"})
        self.assertEqual(outcome.returncode, 2)
        self.assertIn("rule a.forbid: scope src/**/*.cpp matched no files", outcome.stderr)

    def test_unevaluated_rule_fails_the_run(self):
        class Dropping(RuleSet):
            def __init__(self):
                self.serving = None
                super().__init__("dropping", ("src",))

            @property
            def rules(self):
                if self.serving is None:
                    return self._rules
                self.serving += 1
                return self._rules if self.serving == 1 else self._rules[:-1]

            @rules.setter
            def rules(self, value):
                self._rules = value

        rules = Dropping()
        rules.add(Forbid(id="a", scope=("src/**",), pattern=Lit("x"), message="{path}"))
        rules.add(Forbid(id="b", scope=("src/**",), pattern=Lit("y"), message="{path}"))
        rules.serving = 0
        result = run(rules, MemoryTree({"src/a.cpp": "z"}, ("src",)))
        self.assertEqual(result.exit_code, 2)
        self.assertIn("only 1 of 2 registered rules were evaluated", result.failures)

    def test_missing_needed_file_is_a_violation_and_its_rules_are_skipped(self):
        rules = self.ruleset()
        rules.add(Require(id="b.require", path="src/gone.cpp", pattern=Lit("ok"), message="{path} lacks ok"))
        rules.add(Count(id="c.count", path="src/gone.cpp", pattern=Lit("x"), expected=0, message="{path}"))
        outcome = run_check(rules, {"src/a.cpp": "fork();"})
        self.assertEqual(outcome.stderr, "fork in src/a.cpp\nrequired file is missing: src/gone.cpp\nstrict: 2 violations\n")
        self.assertEqual(outcome.result.skipped, {"b.require": ("src/gone.cpp",), "c.count": ("src/gone.cpp",)})
        self.assertEqual(outcome.returncode, 1)

    def test_registration_refuses_unsafe_declarations(self):
        rules = self.ruleset()
        with self.assertRaises(RuleSetError):
            rules.add(Forbid(id="a.forbid", scope=("src/*.cpp",), pattern="x", message=""))
        with self.assertRaises(RuleSetError):
            rules.add(Forbid(id="root.scan", scope=("**/*.cpp",), pattern="x", message=""))
        with self.assertRaises(RuleSetError):
            rules.add(Forbid(id="other.root", scope=("build/**",), pattern="x", message=""))
        with self.assertRaises(RuleSetError):
            rules.add(Forbid(id="bad.view", scope=("src/**",), view="nope", pattern="x", message=""))
        with self.assertRaises(ValueError):
            Forbid(id="two places", scope=("src/**",), pattern="x", message="")
        with self.assertRaises(ValueError):
            RuleSet("rooted", ("",))

    def test_extra_views_register_on_the_rule_set(self):
        rules = RuleSet("views", ("src",))

        @rules.view("upper")
        def upper(source):
            return source.text.upper()

        rules.add(Forbid(id="v", scope=("src/**",), view="upper", pattern=Lit("FORK"), message="{path}"))
        self.assertEqual(run_check(rules, {"src/a.cpp": "fork"}).returncode, 1)


class CMakeTextTests(unittest.TestCase):
    def test_invocations_skip_comments_and_split_arguments(self):
        text = (
            '# target_link_libraries(core Qt6::Core)\n'
            '#[[ target_link_libraries(core Qt6::Gui) ]]\n'
            'target_link_libraries( core PRIVATE "a b" [=[c)d]=] $<IF:$<BOOL:x>,y,z>)\n'
            'if(A AND (B OR C))\nendif()\n'
        )
        found = cmake_text.invocations(text, "TARGET_LINK_LIBRARIES", "core")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].arguments, ("core", "PRIVATE", "a b", "c)d", "$<IF:$<BOOL:x>,y,z>"))
        self.assertEqual([c.name for c in cmake_text.commands(text)], ["target_link_libraries", "if", "endif"])


class ScopeTests(unittest.TestCase):
    def test_globs_and_exclusions_match_normalized_posix_paths(self):
        paths = (
            "src/one/deep/z1.cpp",
            "./src//.hidden.cpp",
            "src/one/Case.CPP",
            "src/one/part[1].cpp",
            "src/top.cpp",
            "src/one/b2.cpp",
            "src/one/win\\name.cpp",
        )
        cases = (
            ("src//./**/*.cpp/", ()),
            ("src/**/[a-z]?.cpp", ("src/one/**",)),
            ("src/**/*.CPP", ()),
            ("src/**/part[[]1].cpp", ()),
            ("src/**", ("src/.hidden.cpp", "src/**/win\\*.cpp")),
            ("src/***/?.cpp", ()),
            ("src/**/absent*.cpp", ()),
        )
        rules = RuleSet("scope", ("src",))
        tree = MemoryTree({"README.md": "", ".": ""}, rules.scan_roots)
        context = Context(rules, tree, prefilter=True)

        # Use an unsorted listing with noncanonical spelling to verify that
        # matching normalizes both inputs while the result retains tree paths.
        with patch.object(tree, "listing", return_value=paths) as listing:
            for pattern, exclude in cases:
                with self.subTest(pattern=pattern, exclude=exclude):
                    selected = {"README.md"}
                    selected.update(path for path in paths if PurePosixPath(path).full_match(pattern))
                    expected = tuple(sorted(
                        path for path in selected
                        if not any(PurePosixPath(path).full_match(item) for item in exclude)
                    ))
                    self.assertEqual(context.scope((pattern, "README.md"), exclude), expected)
            listing.assert_called_once_with()

    def test_explicit_paths_use_exact_lookup_and_posix_exclusions(self):
        rules = RuleSet("scope", ("src",))
        tree = MemoryTree({"src/a.cpp": "", ".": ""}, rules.scan_roots)
        context = Context(rules, tree, prefilter=True)
        with patch.object(tree, "listing", side_effect=AssertionError("explicit paths must not scan")):
            self.assertEqual(context.scope(("./src/a.cpp",)), ())
            self.assertEqual(context.scope(("src/a.cpp",), ("src/./a.cpp/",)), ())
            self.assertEqual(context.scope((".",), ("*",)), (".",))
            self.assertEqual(context.scope((".",), ("./",)), ())


class CommandLineTests(unittest.TestCase):
    def run_gate(self, *arguments, python=sys.executable):
        program = (
            "import sys; sys.path[:0] = [sys.argv.pop(1), sys.argv.pop(1)]\n"
            "import sample_rules\n"
            "from cpp_architecture_rules import cli\n"
            "raise SystemExit(cli.main(sys.argv[1:], {'sample': sample_rules.build}, prog='gate'))\n"
        )
        return subprocess.run(
            [python, "-c", program, str(SCRIPTS), str(HERE), *arguments],
            capture_output=True,
            text=True,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )

    def test_disk_corpus_passes_and_a_violation_exits_1(self):
        self.assertEqual(self.run_gate("--root", str(CORPUS), "--gate", "sample").returncode, 0)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path, data in corpus_files().items():
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_bytes(data)
            (root / "src/ui/src/start.cpp").write_bytes(b"void f() { QProcess p; }\r\n")
            (root / "build/src").mkdir(parents=True)
            (root / "build/src/ignored.cpp").write_bytes(b"QProcess p;\n")
            outcome = self.run_gate("--root", str(root), "--gate", "sample")
            self.assertEqual(outcome.returncode, 1, outcome.stderr)
            self.assertIn("ownership violation in src/ui/src/start.cpp;", outcome.stderr)
            self.assertNotIn("build/", outcome.stderr)

    def test_missing_root_and_bad_usage_exit_2(self):
        outcome = self.run_gate("--root", str(HERE / "no-such-root"), "--gate", "sample")
        self.assertEqual(outcome.returncode, 2)
        self.assertIn("--root is not a directory", outcome.stderr)
        self.assertEqual(self.run_gate("--gate", "nope", "--root", str(CORPUS)).returncode, 2)

    def test_list_rules(self):
        outcome = self.run_gate("--root", str(CORPUS), "--gate", "sample", "--list-rules")
        self.assertEqual(outcome.returncode, 0)
        self.assertIn("process.owner\tEffectOwner\n", outcome.stdout)


class FloorTests(unittest.TestCase):
    def test_refusal_names_required_found_and_path(self):
        message = cpp_architecture_rules.python_refusal((3, 12, 9), "interpreters/python3.12")
        self.assertEqual(
            message,
            "cpp-architecture-rules requires Python 3.13 or newer; this is 3.12.9 at interpreters/python3.12.\n",
        )
        self.assertIsNone(cpp_architecture_rules.python_refusal((3, 13, 0), "x"))

    def test_guard_parses_on_old_interpreters(self):
        # The guard must stay readable by the interpreters it refuses.
        source = (SCRIPTS / "cpp_architecture_rules" / "__init__.py").read_text(encoding="utf-8")
        for modern in ("match ", ":=", "f\"", "f'", "from __future__"):
            self.assertNotIn(modern, source)


if __name__ == "__main__":
    unittest.main()
