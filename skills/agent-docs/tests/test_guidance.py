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
