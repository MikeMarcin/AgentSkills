"""Secret scan checks in disposable repositories.

The first class needs no scanner. The second runs the pinned program and is
skipped until `secret_scan.py setup` has installed it.
"""
import importlib.util
import io
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
import unittest
from unittest import mock
import zipfile

SKILL = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("secret_scan", SKILL / "scripts/secret_scan.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

# Assembled here so this file never contains a token-shaped literal.
TOKEN = "ghp_" + "8xYt3QmP" + "7vRs9WkL" + "2nBd6FcH" + "5jAz4UeG" + "0iOp"
OTHER = "ghp_" + "9aZs2WnQ" + "6uRt8VkM" + "3mCe7GbJ" + "4hBy5TfH" + "1jPq"
LINE = f"token = {TOKEN}\n"
EXCEPTION = """
[[rules]]
id = "github-pat"
[[rules.allowlists]]
description = "Synthetic token."
condition = "AND"
regexTarget = "secret"
paths = ['''%s''']
regexes = ['''^%s$''']
"""
# A value excused for one detector is still reported by the next one that
# matches it, and the config file is scanned as well.
WIDER = """
[[allowlists]]
description = "Synthetic token."
condition = "AND"
regexTarget = "secret"
targetRules = ["github-pat", "generic-api-key"]
paths = ['''%s''', '''^\\.mask/skill-config/secret-scan/config\\.toml$''']
regexes = ['''^%s$''']
"""


def installed():
    try:
        return bool(tool.scanner())
    except tool.ToolError:
        return False


def zipped(text=LINE):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as package:
        package.writestr("inner.txt", text)
    return data.getvalue()


class Fixture(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.repo = self.root / "project"
        self.repo.mkdir()
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith("GIT_") and key not in ("CI", "GITHUB_ACTIONS")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", PYTHONDONTWRITEBYTECODE="1")
        self.git("init", "--quiet", "--template=", "-b", "main")
        for key, value in (("user.name", "Fixture"), ("user.email", "fixture@example.invalid"),
                           ("commit.gpgsign", "false")):
            self.git("config", key, value)
        # Installed the way consumers see it: a link the project does not track.
        self.link = self.repo / ".agents/skills/secret-scan"
        self.link.parent.mkdir(parents=True)
        self.link.symlink_to(SKILL, target_is_directory=True)
        self.write(".gitignore", "/.agents/\n")
        self.write(".mask.json", '{"skills": [{"id": "secret-scan"}]}\n')
        self.commit("start")

    def git(self, *args, status=0, cwd=None):
        result = subprocess.run(["git", *args], cwd=cwd or self.repo, env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stderr)
        self.clean(result)
        return result

    def write(self, name, content):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        return path

    def commit(self, message="change", **options):
        self.git("add", "--all")
        return self.git("commit", "--quiet", "-m", message, **options)

    def clean(self, result):
        output = result.stdout + result.stderr
        self.assertFalse(TOKEN in output or OTHER in output, "Output contains a synthetic secret")

    def scan(self, *args, status=0, env=None):
        result = subprocess.run([sys.executable, self.link / "scripts/secret_scan.py", *map(str, args)],
                                cwd=self.repo, env=dict(self.env, **(env or {})), capture_output=True, text=True)
        self.clean(result)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def rows(self, *args, status=1):
        return [json.loads(line) for line in self.scan(*args, status=status).splitlines() if line.startswith("{")]


class WithoutScanner(Fixture):
    def rules(self, text):
        self.write(tool.CONFIG, text)
        return tool.project_rules(self.repo)

    def test_missing_or_changed_scanner_is_not_a_pass(self):
        cache = {"XDG_CACHE_HOME": str(self.root / "cache")}
        self.assertIn("setup", self.scan("staged", status=2, env=cache))
        with mock.patch.dict(os.environ, cache):
            binary = tool.pinned()[2]
        binary.parent.mkdir(parents=True)
        binary.write_text("#!/bin/sh\ntouch ran\nexit 0\n")
        binary.chmod(0o700)
        for mode in ("staged", "tracked", "history", "all"):
            self.scan(mode, status=2, env=cache)
        self.assertFalse((self.repo / "ran").exists(), "An unpinned program was started")

    def test_setup_refuses_a_download_that_does_not_match(self):
        with mock.patch.dict(os.environ, XDG_CACHE_HOME=str(self.root / "cache")), \
                mock.patch.object(tool.urllib.request, "urlopen", return_value=io.BytesIO(b"other")) as download:
            with self.assertRaisesRegex(tool.ToolError, "Nothing was installed"):
                tool.setup()
            self.assertFalse(tool.pinned()[2].exists())
        self.assertIn("/download/v1.10.1/", download.call_args.args[0])

    def test_hosted_ci_is_refused(self):
        self.assertIn("hosted CI", self.scan("tracked", status=2, env={"CI": "true"}))

    def test_project_config_cannot_weaken_the_scan(self):
        exact = EXCEPTION % (r"^docs/example\.md$", TOKEN)
        self.assertEqual(len(self.rules(exact)[0]), 1)
        broad = {
            "default detectors": "[extend]\nuseDefault = false\n",
            "path filter": 'prefilter = "true"\n',
            "whole file": exact.replace(f"regexes = ['''^{TOKEN}$''']", ""),
            "whole rule": exact.replace(r"paths = ['''^docs/example\.md$''']", ""),
            "either one": exact.replace('"AND"', '"OR"'),
            "open path": exact.replace("^docs", "docs"),
            "open value": exact.replace(f"{TOKEN}$", TOKEN),
            "empty list": exact.replace(r"['''^docs/example\.md$''']", "[]"),
            "stop words": exact + 'stopwords = ["ghp"]\n',
            "replaced detector": '[[rules]]\nid = "github-pat"\nregex = "x"\n',
            "filtered detector": '[[rules]]\nid = "github-pat"\nfilter = "true"\n',
            "every rule": exact.replace('[[rules]]\nid = "github-pat"\n[[rules.allowlists]]', "[[allowlists]]"),
            "not TOML": "rules = [" + TOKEN,
        }
        for name, text in broad.items():
            with self.subTest(name), self.assertRaises(tool.ToolError) as caught:
                self.rules(text)
            self.assertNotIn(TOKEN, str(caught.exception))

    def test_policy_places_exceptions_where_each_pass_reports_files(self):
        rules, _ = self.rules(EXCEPTION % (r"^a \"é\"\\b|c$", TOKEN))
        for prefix in ("", "input/files/", "archives/[0-9]+/"):
            data = tomllib.loads(tool.policy(rules, [], prefix))
            self.assertEqual((data["prefilter"], data["extend"]), ("false", {"useDefault": True}))
            self.assertEqual(data["rules"][0]["allowlists"][0]["paths"], [f'^{prefix}(?:a \\"é\\"\\\\b|c)$'])
        self.assertEqual(tomllib.loads(tool.policy(rules, [], None))["rules"][0]["allowlists"], [])

    def test_scanner_log_gives_unread_inputs_and_bytes(self):
        done = b"5:01PM INF scanned ~1234 bytes (1.23 KB) in 9ms\n"
        lines = (done + b'5:01PM WRN leaks found: 3\n5:01PM WRN skipping error="bad" path=input/a.zip\n'
                 b'5:01PM WRN skipping path="input/a \\u00e9.zip"\n5:01PM WRN something else\n'
                 b'5:01PM DBG using config\n5:01PM DBG skipping binary file mime_type=application/pdf path=input/b.md\n')
        self.assertEqual(tool.read_log(lines), (["input/a.zip", "input/a é.zip", None], ["input/b.md"], 1234))
        for log in (done + b"5:01PM ERR " + TOKEN.encode(), b"", b"5:01PM INF no leaks found\n", done + done):
            with self.assertRaises(tool.ToolError):
                tool.read_log(log)

    def test_bytes_the_scanner_did_not_read_are_never_a_pass(self):
        self.write("a.txt", "four")
        self.write("é/b.bin", b"\0\x89PNG")
        self.git("add", ".")
        known = sum(path.stat().st_size for path in self.repo.rglob("*")
                    if path.is_file() and not {".git", ".agents"} & set(path.relative_to(self.repo).parts))

        def scan(size):
            with mock.patch.object(tool, "scanner", return_value=Path("unused")), \
                    mock.patch.object(tool, "inspect", side_effect=lambda *a: ([], [], [], size)), \
                    mock.patch("sys.stdout", new_callable=io.StringIO) as output:
                return tool.scan(self.repo, "tracked"), output.getvalue()

        self.assertEqual(scan(known)[0], 0)
        for size in (known - 1, known + 1, 0):
            status, output = scan(size)
            self.assertEqual(status, 2)
            self.assertIn(f"INCOMPLETE, the scanner read {size} of {known} bytes", output)
        # An archive counts as its contents, so it must not make up a shortfall.
        self.write("c.zip", zipped())
        self.git("add", ".")
        self.assertEqual([scan(size)[0] for size in (known - 1, known)], [2, 0])


@unittest.skipUnless(installed(), "Run secret_scan.py setup to exercise the pinned scanner.")
class WithScanner(Fixture):
    def test_staged_reads_the_index_and_tracked_reads_the_disk(self):
        self.write("tests/a b.md", LINE)
        self.scan("tracked")  # Not tracked yet.
        self.git("add", ".")
        self.assertEqual(self.rows("staged")[0], {"file": "tests/a b.md", "line": 1, "rule": "github-pat"})
        self.write("tests/a b.md", "clean\n")
        self.scan("staged", status=1)
        self.scan("tracked")
        self.git("add", ".")
        self.write("tests/a b.md", LINE)
        self.scan("staged")
        self.scan("tracked", status=1)

    def test_nothing_in_the_checkout_can_hide_a_secret_or_run_a_program(self):
        self.write("notes.md", LINE.rstrip() + " # gitleaks:allow betterleaks:allow\n")
        for name in (".betterleaks.toml", ".gitleaks.toml"):
            self.write(name, 'prefilter = "true"\n')
        self.write(".gitattributes", "* -diff diff=hide filter=hide\n")
        self.git("add", ".")
        for name in (".betterleaksignore", ".gitleaksignore"):
            self.write(name, "notes.md:github-pat:1\n")
        self.commit()
        program = self.root / "program"
        program.write_text(f"#!/bin/sh\ntouch '{self.root}/ran'\n")
        program.chmod(0o700)
        for key in ("core.fsmonitor", "diff.external", "diff.hide.textconv", "diff.hide.command",
                    "filter.hide.clean", "filter.hide.smudge"):
            self.git("config", key, str(program))
        (self.root / "ran").unlink(missing_ok=True)
        ambient = {"BETTERLEAKS_CONFIG": str(self.repo / ".betterleaks.toml"),
                   "GITLEAKS_CONFIG_TOML": 'prefilter="true"', "BETTERLEAKS_VALIDATION": "true"}
        for mode in ("tracked", "history", "all"):
            self.assertIn("notes.md", self.scan(mode, status=1, env=ambient))
        self.assertFalse((self.root / "ran").exists(), "Repository config started a program")

    def test_history_covers_deleted_files_archives_and_zero_bytes(self):
        for name, content in (("old.txt", LINE), ("zero.txt", b"\0\n" + LINE.encode()), ("same.bin", zipped()),
                              ("old.zip", zipped())):
            self.write(name, content)
            self.commit()
            added = self.git("rev-parse", "HEAD").stdout.strip()
            (self.repo / name).unlink()
            self.commit()
        self.scan("tracked")
        rows = self.rows("history")
        self.assertEqual({row["file"] for row in rows}, {"old.txt", "zero.txt", "old.zip!inner.txt"})
        self.assertEqual({row["commit"] for row in rows if "zip" in row["file"]}, {added})

    def test_history_covers_merges_and_every_ref(self):
        self.git("checkout", "--quiet", "-b", "side")
        self.write("side.txt", "side\n")
        self.commit()
        self.git("checkout", "--quiet", "main")
        self.write("main.txt", "main\n")
        self.commit()
        self.git("merge", "--quiet", "--no-commit", "--no-ff", "side")
        self.write("merge.txt", LINE)
        self.commit()
        merge = self.git("rev-parse", "HEAD").stdout.strip()
        self.git("checkout", "--quiet", "--detach", "side")
        self.git("branch", "--force", "main", "side")
        self.scan("history")
        self.git("tag", "kept", merge)
        self.assertEqual({(row["file"], row["commit"]) for row in self.rows("history")}, {("merge.txt", merge)})

    def test_skipped_input_is_never_a_pass(self):
        self.write("whole.zip", zipped())
        self.write("damaged é.zip", zipped()[:-30])
        self.git("add", ".")
        for mode in ("staged", "tracked"):
            output = self.scan(mode, status=2)
            self.assertIn("INCOMPLETE", output)
            self.assertIn("damaged \\u00e9.zip", output)
            self.assertIn("whole.zip!inner.txt", output)
        self.commit()
        self.assertIn("damaged", self.scan("history", status=2))
        self.git("rm", "--quiet", "--cached", "damaged é.zip", "whole.zip")
        pointer = b"version https://git-lfs.github.com/spec/v1\noid sha256:" + b"0" * 64 + b"\nsize 123\n"
        self.write("asset.zip", pointer)
        self.git("add", "asset.zip")
        self.assertIn("LFS", self.scan("staged"))
        self.write("asset.zip", pointer + b"more\n")
        self.git("add", "asset.zip")
        self.scan("staged", status=2)
        (self.repo / "asset.zip").unlink()
        self.assertIn("missing from disk", self.scan("tracked", status=2))

    def test_missing_history_is_never_a_pass(self):
        self.write("a.txt", "one\n")
        self.commit()
        head = self.git("rev-parse", "HEAD").stdout.strip()
        (self.repo / ".git/shallow").write_text(head + "\n")
        self.assertIn("shallow", self.scan("history", status=2))
        (self.repo / ".git/shallow").unlink()
        self.git("config", "remote.origin.url", "https://127.0.0.1:9/never")
        self.git("config", "remote.origin.promisor", "true")
        (self.repo / ".git/objects" / head[:2] / head[2:]).unlink()
        self.scan("history", status=2)

    def test_secret_in_a_file_name_is_hidden(self):
        self.write(f"keys/{TOKEN}-{OTHER}.txt", LINE)
        self.write(f"ü {OTHER}/damaged.zip", zipped()[:-30])
        self.git("add", ".")
        output = self.scan("staged", status=2)
        self.assertIn('"keys/[hidden]-[hidden].txt"', output)
        self.assertIn('[hidden]/damaged.zip"', output)
        self.write("plain/name.txt", LINE)
        self.git("add", ".")
        self.assertIn('"plain/name.txt"', self.scan("staged", status=2))

    def test_project_rules_apply_in_every_mode(self):
        self.write(tool.CONFIG, WIDER % (r"^docs/example\.md$", TOKEN)
                   + '[[rules]]\nid = "local-door-code"\nregex = \'\'\'door-[0-9]{6}\'\'\'\nkeywords = ["door-"]\n')
        self.write("docs/example.md", LINE)
        self.commit()
        for mode in ("tracked", "history"):
            self.scan(mode)
        self.write("docs/other.md", LINE)
        self.write("docs/example.md", LINE + f"token = {OTHER}\n")
        self.write("door.txt", "door-" + "482913\n")
        self.git("add", ".")
        expected = {("docs/example.md", 2, "github-pat"), ("docs/other.md", 1, "github-pat"),
                    ("door.txt", 1, "local-door-code")}
        self.assertEqual({(r["file"], r["line"], r["rule"]) for r in self.rows("staged")}, expected)
        self.commit()
        self.assertEqual({(r["file"], r["line"], r["rule"]) for r in self.rows("history")}, expected)

    def test_a_scanner_that_cannot_run_is_not_a_pass(self):
        cache = {"XDG_CACHE_HOME": str(self.root / "cache")}
        with mock.patch.dict(os.environ, cache):
            copy = tool.pinned()[2]
        copy.parent.mkdir(parents=True)
        copy.write_bytes(tool.scanner().read_bytes())
        copy.chmod(0o600)
        self.assertIn("setup", self.scan("tracked", status=2, env=cache))
        copy.chmod(0o700)
        self.scan("tracked", env=cache)

    def test_a_file_that_starts_like_a_binary_format_is_read(self):
        expected = set()
        for number, start in enumerate((b"SQLite is in the public domain.\n", b"MZ\n", b"%PDF is a format.\n", b"%!PS-Adobe-3.0\n")):
            self.write(f"notes/{number} é.txt", start + b"\n" * number + LINE.encode())
            expected.add((f"notes/{number} é.txt", start.count(b"\n") + number + 1))
        self.git("add", ".")
        for mode in ("staged", "tracked"):
            self.assertEqual({(row["file"], row["line"]) for row in self.rows(mode)}, expected)
        self.write(tool.CONFIG, WIDER % (r"^notes/[0-3] é\.txt$", TOKEN))
        self.scan("tracked")
        # The first name checked must not turn off the check of the others.
        self.write("MZ.txt", LINE)
        self.write(f"MZ {TOKEN}.txt", LINE)
        self.git("add", ".")
        self.assertEqual({row["file"] for row in self.rows("staged")}, {"MZ.txt", "MZ [hidden].txt"})
        package = io.BytesIO()
        with zipfile.ZipFile(package, "w") as archive:
            archive.writestr("data.db", "SQLite format 3\0" + LINE)
        self.write("data.zip", package.getvalue())
        self.write("real.pdf", b"%PDF-1.7\n%\x93\x8c\n" + LINE.encode())
        self.git("add", ".")
        output = self.scan("staged", status=1)
        self.assertIn("1 program, document or database files inside archives not read", output)
        self.assertIn("1 PDF files not read", output)
        self.assertNotIn("real.pdf", output)
        self.assertNotIn("INCOMPLETE", output)

    def test_a_finding_over_several_lines_gives_its_last_line_and_can_be_filtered(self):
        self.write(tool.CONFIG, """[[rules]]
id = "local-door-code"
regex = '''door[ ]=\\s*([a-z]+-[0-9]{6})'''
secretGroup = 1
keywords = ["door"]
filter = '''matchesAny(attributes["path"], [`\\.lua$`])'''
""")
        for name in ("door.txt", "door.lua"):
            self.write(name, "\ndoor =\n" + "front-" + "482913\n")
        self.git("add", ".")
        row = {"file": "door.txt", "line": 2, "rule": "local-door-code", "last_line": 3}
        self.assertEqual(self.rows("staged"), [row])
        self.commit()
        rows = self.rows("history")
        self.assertEqual([{key: r[key] for key in row} for r in rows], [row])

    def test_folder_is_scanned_with_project_rules(self):
        package = self.root / "package"
        (package / "data").mkdir(parents=True)
        (package / "data/settings.txt").write_text(LINE)
        (package / ".gitleaksignore").write_text("data/settings.txt:github-pat:1\n")
        (package / "link").symlink_to(TOKEN)
        self.assertEqual({row["file"] for row in self.rows("folder", package)}, {"data/settings.txt", "link"})
        self.write(tool.CONFIG, WIDER % (r"^(data/settings\.txt|link)$", TOKEN))
        self.scan("folder", package)
        self.scan("folder", self.root / "absent", status=2)

    def test_hook_blocks_commits_and_fails_closed(self):
        self.scan("install-hook")
        self.scan("install-hook")
        self.write("a.txt", "one\n")
        self.commit()
        self.write("a.txt", LINE)
        self.assertIn("a.txt", self.git("commit", "--quiet", "--all", "-m", "blocked", status=1).stderr)
        self.write("a.txt", "two\n")
        worktree = self.root / "worktree"
        self.git("worktree", "add", "--quiet", "-b", "other", str(worktree))
        (worktree / "b.txt").write_text("b\n")
        self.git("add", ".", cwd=worktree)
        self.assertIn("mask register", self.git("commit", "-m", "blocked", status=1, cwd=worktree).stderr)
        # A branch that never selected the skill keeps working.
        self.git("rm", "--quiet", ".mask.json", cwd=worktree)
        self.git("commit", "--quiet", "-m", "allowed", cwd=worktree)
        self.scan("remove-hook")
        hook = self.repo / ".git/hooks/pre-commit"
        self.assertFalse(hook.exists())
        hook.write_text("#!/bin/sh\nexit 0\n")
        for action in ("install-hook", "remove-hook"):
            self.scan(action, status=2)
        self.assertEqual(hook.read_text(), "#!/bin/sh\nexit 0\n")
        self.git("config", "core.hooksPath", str(self.root))
        self.assertIn("core.hooksPath", self.scan("install-hook", status=2))

    @unittest.skipUnless(sys.platform == "darwin", "Only macOS blocks the scanner's network access.")
    def test_scanner_has_no_network(self):
        blocked = subprocess.run([*tool.SANDBOX, sys.executable, "-c",
                                  f"import sys; sys.path.insert(0, {str(SKILL / 'scripts')!r}); "
                                  "import secret_scan; sys.exit(not secret_scan.network_blocked())"],
                                 env=self.env, capture_output=True)
        self.assertEqual(blocked.returncode, 0, "The sandbox profile does not block the network")
        script = [sys.executable, self.link / "scripts/secret_scan.py", "tracked"]
        already = subprocess.run([*tool.SANDBOX, *script], cwd=self.repo, env=self.env, capture_output=True)
        self.assertEqual(already.returncode, 0, already.stderr)
        # A sandbox that allows the network also stops the scan from adding its own.
        open_sandbox = [tool.SANDBOX[0], "-p", "(version 1)(allow default)"]
        refused = subprocess.run([*open_sandbox, *script], cwd=self.repo, env=self.env, capture_output=True)
        self.assertEqual(refused.returncode, 2)
        self.assertIn(b"nothing was scanned", refused.stderr)

    @unittest.skipUnless(os.name == "posix", "Uses POSIX signals.")
    def test_interruption_leaves_nothing_behind(self):
        scratch = self.root / "scratch"
        scratch.mkdir()
        process = subprocess.Popen([sys.executable, "-c", "import runpy, signal, sys; "
                                    "signal.signal(signal.SIGINT, signal.default_int_handler); "
                                    "sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')",
                                    str(self.link / "scripts/secret_scan.py"), "tracked"], cwd=self.repo,
                                   env=dict(self.env, TMPDIR=str(scratch)), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        while process.poll() is None and not list(scratch.iterdir()):
            time.sleep(0.001)
        process.send_signal(signal.SIGINT)
        process.communicate(timeout=30)
        self.assertEqual((process.returncode, list(scratch.iterdir())), (130, []))


if __name__ == "__main__":
    unittest.main()
