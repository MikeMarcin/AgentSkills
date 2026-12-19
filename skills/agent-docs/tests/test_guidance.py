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
                venv.create(env, with_pip=False, symlinks=sys.platform!="win32")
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
