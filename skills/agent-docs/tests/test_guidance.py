import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import venv

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/agent_docs.py"


def run(root, *args, python=sys.executable, script=SCRIPT, code=0):
    r = subprocess.run(
        [python, "-I", script, "--root", root, *args], capture_output=True, text=True
    )
    if r.returncode != code:
        raise AssertionError(r.stdout + r.stderr)
    return json.loads(r.stdout)


class Guidance(unittest.TestCase):
    def test_clean_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            for variant in ("small", "multi"):
                root = Path(tmp) / variant
                env = Path(tmp) / ("env-" + variant)
                root.mkdir()
                if variant == "multi":
                    for name in ("lib", "app"):
                        (root / name).mkdir()
                    (root / "AGENTS.md").write_text("Keep me.")
                venv.create(env, with_pip=False, symlinks=sys.platform != "win32")
                entry = env / "agent_docs.py"
                shutil.copyfile(SCRIPT, entry)
                python = env / (
                    "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
                )

                def scaffold(*args):
                    return run(root, "scaffold", *args, python=python, script=entry)

                first = scaffold()
                self.assertEqual(first, scaffold())
                self.assertEqual(first, scaffold("--apply"))
                self.assertEqual(scaffold("--apply"), [])
                if variant == "multi":
                    self.assertEqual((root / "AGENTS.md").read_text(), "Keep me.")
                self.assertEqual(
                    len(list(root.iterdir())), 2 if variant == "small" else 4
                )

    def test_current(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            root.mkdir()

            def git(*cmd):
                return subprocess.run(
                    ["git", "-C", root, *cmd],
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout.strip()

            git("init", "-b", "main")
            run(root, "scaffold", "--apply")
            (root / "lib").mkdir()
            (root / "lib/code").write_text("parse()")
            (root / "AGENTS.md").write_text(
                "Rule format = fixed\n## Task: test\nCheck tests\n## Task: build\nBuild only"
            )
            cfg = dict(
                schema="agent-docs.v1",
                sources=[
                    dict(
                        path="guide.md",
                        status="current",
                        scope="lib",
                        tasks=["test"],
                        anchors=[dict(path="lib/code", text="parse()")],
                    )
                ],
            )
            (root / ".agent-docs.json").write_text(json.dumps(cfg))
            (root / "guide.md").write_text("[Read](lib/code#L1)")
            child = root / "lib/AGENTS.md"
            child.write_text("Use local rules")
            git("add", ".")
            git(
                "-c",
                "user.name=Test",
                "-c",
                "user.email=t@example.invalid",
                "commit",
                "-m",
                "first",
            )
            before = run(root, "context", "lib/code", "--task", "test")
            self.assertNotIn("Build only", str(before))
            self.assertNotIn(
                "guide.md", str(run(root, "context", "lib/code", "--task", "build"))
            )
            other = root.parent / "other"
            git("worktree", "add", "--detach", other)
            self.assertEqual(
                before, run(other, "context", "lib/code", "--task", "test")
            )
            child.write_text(
                "Rule format = changed\n[bad](../absent)\n[escape](../../outside)\n`touch trap`"
            )
            (root / "lib/code").write_text("replaced")
            broken = run(root, "validate", "lib/code", "--task", "test", code=2)
            for reason in ["conflict format", "absent", "outside", "lost anchor"]:
                self.assertIn(reason, str(broken["issues"]))
            self.assertFalse((root / "trap").exists())
            self.assertEqual(
                run(root, "validate", "lib/code", "--task", "test", "--rev", "HEAD")[
                    "issues"
                ],
                [],
            )

    def test_contract_diff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def git(*args):
                return subprocess.run(
                    [
                        "git",
                        "-C",
                        root,
                        "-c",
                        "user.name=Test",
                        "-c",
                        "user.email=test@example.invalid",
                        *args,
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout

            git("init", "-b", "main")
            run(root, "scaffold", "--apply")
            config = root / ".agent-docs.json"
            cfg = json.loads(config.read_bytes())
            cfg["sources"].append(
                dict(kind="contract", path="spec.md", scope="app.py", status="current")
            )
            config.write_text(json.dumps(cfg))
            for value in [1, 2]:
                if value == 2:
                    git("switch", "-c", "proposal")
                (root / "app.py").write_text(f"limit = {value}\n")
                (root / "check.py").write_text(
                    f"from app import limit\nassert limit == {value}\n"
                )
                (root / "spec.md").write_text(
                    f"Allow {value} per request. [Why](adr.md)\n"
                )
                (root / "adr.md").write_text(
                    f"Batch size {value} fits the fixture. Larger batches exceed memory.\n"
                )
                git("add", ".")
                git("commit", "-m", str(value))
                subprocess.run([sys.executable, "-B", root / "check.py"], check=True)
            self.assertEqual(
                set(git("diff", "--name-only", "main...HEAD").splitlines()),
                {"app.py", "check.py", "spec.md", "adr.md"},
            )
            for ref, value in [("main", 1), ("HEAD", 2)]:
                result = run(
                    root, "context", "app.py", "--task", "change", "--rev", ref
                )
                self.assertIn(f"Allow {value}", result["matches"][-1]["text"])
                self.assertIn("Larger batches", git("show", ref + ":adr.md"))
