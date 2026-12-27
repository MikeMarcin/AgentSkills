"""The shared library works without implement-rfc, and its packaged copy cannot drift unnoticed."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import sync_toolkit_core as sync

CORE, PACKAGE = sync.ROOT / "spec-toolkit-core", sync.ROOT / "skills/implement-rfc"


class Core(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.core, self.package = (Path(temp.name) / p.name for p in (CORE, PACKAGE))
        shutil.copytree(CORE, self.core, ignore=shutil.ignore_patterns("__pycache__"))

    def test_every_module_loads_with_nothing_else_present(self):
        names = [p.stem for p in (self.core / "scripts").glob("*.py")]
        code = f"import sys; sys.path.insert(0, {str(self.core / 'scripts')!r}); [__import__(n) for n in {names!r}]"
        result = subprocess.run([sys.executable, "-B", "-I", "-c", code], capture_output=True, text=True, cwd=self.core)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_drift_and_a_dependency_on_the_package_are_found(self):
        for folder in sync.FOLDERS:
            shutil.copytree(PACKAGE / folder, self.package / folder, ignore=shutil.ignore_patterns("__pycache__"))
        self.assertEqual(sync.problems(self.core, self.package), [])
        edited = self.package / "scripts/board_client.py"
        edited.write_text("# edited in the wrong place\n")
        self.assertIn("board_client.py differs", "".join(sync.problems(self.core, self.package)))
        self.assertEqual(sync.problems(self.core, self.package, write=True), [])
        self.assertEqual(edited.read_bytes(), (self.core / "scripts/board_client.py").read_bytes())
        for line in ("import threaded", "def f():\n    from run_slice import main"):
            (self.core / "scripts/added.py").write_text(line)
            self.assertIn("belongs to implement-rfc", "".join(sync.problems(self.core, self.package, write=True)))


if __name__ == "__main__":
    unittest.main()
