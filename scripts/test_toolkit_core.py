"""The shared library works without implement-rfc, and its packaged copies cannot drift unnoticed."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import sync_toolkit_core as sync

CORE, SKILLS = sync.ROOT / "spec-toolkit-core", sync.ROOT / "skills"
COMMANDS = ("author-issue", "author-rfc", "author-spec", "implement-issue", "implement-rfc", "implement-spec")


class Core(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.core, self.skills = (Path(temp.name) / p.name for p in (CORE, SKILLS))
        shutil.copytree(CORE, self.core, ignore=shutil.ignore_patterns("__pycache__"))

    def test_every_module_loads_with_nothing_else_present(self):
        names = [p.stem for p in (self.core / "scripts").glob("*.py")]
        code = f"import sys; sys.path.insert(0, {str(self.core / 'scripts')!r}); [__import__(n) for n in {names!r}]"
        result = subprocess.run([sys.executable, "-B", "-I", "-c", code], capture_output=True, text=True, cwd=self.core)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_drift_and_a_dependency_on_the_package_are_found(self):
        for folder in sync.FOLDERS:
            shutil.copytree(SKILLS / "implement-rfc" / folder, self.skills / "implement-rfc" / folder,
                            ignore=shutil.ignore_patterns("__pycache__"))
        for users in sync.REFERENCES.values():
            for skill in users:
                (self.skills / skill / "references").mkdir(parents=True, exist_ok=True)
        self.assertEqual(sync.problems(self.core, self.skills, write=True), [])
        for name in ("implement-rfc/scripts/board_client.py", "author-spec/references/drafting.md",
                     *(f"{skill}/references/specs.md" for skill in sync.REFERENCES["specs.md"])):
            skill, _, relative = name.partition("/")
            edited = self.skills / name
            edited.write_text("# edited in the wrong place\n")
            found, = sync.problems(self.core, self.skills)
            self.assertTrue(found.startswith(f"{relative} differs in {skill}."), found)
            self.assertEqual(sync.problems(self.core, self.skills, write=True), [])
            self.assertEqual(edited.read_bytes(), (self.core / relative).read_bytes())
        (self.core / "references/extra.md").write_text("A rule that no skill carries.")
        self.assertIn("references/extra.md is in only one", "".join(sync.problems(self.core, self.skills)))
        for line in ("import threaded", "def f():\n    from run_slice import main"):
            (self.core / "scripts/added.py").write_text(line)
            self.assertIn("belongs to implement-rfc", "".join(sync.problems(self.core, self.skills, write=True)))


class Commands(unittest.TestCase):
    """Each command works from its own instructions, because MASK installs each skill alone."""

    def test_instructions_stay_inside_their_package(self):
        for name in COMMANDS:
            package = SKILLS / name
            pages = [package / "SKILL.md", *(package / "references" / r for r, users in sync.REFERENCES.items() if name in users)]
            for page in pages:
                text = page.read_text()
                self.assertNotIn("forwards-to", text, page)
                for target in re.findall(r"\]\(([^)#\s]+)", text):
                    if "://" not in target:
                        with self.subTest(page=page, target=target):
                            path = (page.parent / target).resolve()
                            self.assertTrue(path.is_relative_to(package) and path.exists())

    def test_links_to_sections_exist(self):
        for page in [*(CORE / "references").glob("*.md"), *(SKILLS / "implement-rfc/references").glob("*.md")]:
            for target, anchor in re.findall(r"\]\(([\w.-]+\.md)#([\w-]+)\)", page.read_text()):
                headings = re.findall(r"^#+ (.+)$", (page.parent / target).read_text(), re.M)
                self.assertIn(anchor, [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings], page)


if __name__ == "__main__":
    unittest.main()
