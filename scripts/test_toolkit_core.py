"""Shared parts exist once, in spec-toolkit-core, and no command depends on another command's files."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILLS = Path(__file__).resolve().parents[1] / "skills"
CORE = "spec-toolkit-core"
COMMANDS = ("author-issue", "author-rfc", "author-spec", "implement-issue", "implement-rfc", "implement-spec")
OWN = ("references", "scripts", "schemas", "config", "assets", "examples")
LOAD = f"""
Load the `{CORE}` skill. `TOOLS` is its folder. If it isn't installed, say so, give
`mask bundle install agentskills/spec-toolkit` and change nothing."""


def files(folder):
    return [p for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts]


def problems(skills):
    """What breaks the rule, each with the file to look at."""
    found = []
    core = skills / CORE
    shared = {p.read_bytes(): p for p in files(core) if p.name != "LICENSE"}
    names = {p.name for folder in ("references", "scripts", "schemas", "config") for p in files(core / folder)}
    for command in COMMANDS:
        for path in files(skills / command):
            where = path.relative_to(skills).as_posix()
            if "tests" in path.parts:
                continue
            if path.read_bytes() in shared:
                found.append(f"{where} is a copy of {shared[path.read_bytes()].relative_to(skills).as_posix()}")
            elif path.name in names:
                found.append(f"{where} has the name of a shared file")
    for package in (CORE, *COMMANDS):
        for page in files(skills / package):
            if page.suffix != ".md" or {"tests", "examples"} & set(page.relative_to(skills / package).parts):
                continue
            where, text = page.relative_to(skills).as_posix(), page.read_text()
            for other in COMMANDS:
                if other != package and re.search(rf"\b{other}/(?:SKILL\.md|{'|'.join(OWN)})\b", text):
                    found.append(f"{where} points into {other}")
            for target in re.findall(r"`TOOLS/([\w./-]+)`", text):
                if not (core / target).exists():
                    found.append(f"{where} names TOOLS/{target}, which doesn't exist")
            if page.name.startswith("README"):
                continue  # for maintainers, who have the whole repository
            for target in re.findall(r"\]\(([^)#\s]+)", text):
                if "://" not in target:
                    path = (page.parent / target).resolve()
                    if not (path.is_relative_to((skills / package).resolve()) and path.exists()):
                        found.append(f"{where} links to {target}, which isn't in its own skill")
    return found


class Shared(unittest.TestCase):
    def test_every_shared_part_exists_once(self):
        self.assertEqual(problems(SKILLS), [])

    def test_every_command_says_how_to_find_the_shared_parts(self):
        for command in COMMANDS:
            text = (SKILLS / command / "SKILL.md").read_text()
            self.assertIn(LOAD, text, command)
            self.assertEqual(files(SKILLS / command / "scripts"), [])

    def test_each_way_to_break_the_rule_is_found(self):
        cases = (
            ("author-spec/references/guide.md", (SKILLS / CORE / "references/specs.md").read_text(), "is a copy of"),
            ("implement-issue/references/work.md", "Changed.", "has the name of a shared file"),
            ("implement-rfc/scripts/issue_board.py", "pass", "has the name of a shared file"),
            ("author-rfc/references/extra.md", "See `implement-rfc/references/import.md`.", "points into implement-rfc"),
            (f"{CORE}/references/extra.md", "Read implement-spec/SKILL.md.", "points into implement-spec"),
            ("author-rfc/references/extra.md", "Run `TOOLS/scripts/gone.py`.", "which doesn't exist"),
            ("implement-spec/references/extra.md", f"[specs](../../{CORE}/references/specs.md)", "isn't in its own skill"),
        )
        with tempfile.TemporaryDirectory() as temp:
            skills = Path(temp).resolve()
            for name in (CORE, *COMMANDS):
                shutil.copytree(SKILLS / name, skills / name, ignore=shutil.ignore_patterns("__pycache__"))
            for name, text, expected in cases:
                with self.subTest(name=name, expected=expected):
                    path = skills / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(text)
                    found = problems(skills)
                    path.unlink()
                    self.assertTrue(found and all(line.startswith(name) for line in found), found)
                    self.assertIn(expected, found[0])

    def test_every_script_loads_with_nothing_else_present(self):
        with tempfile.TemporaryDirectory() as temp:
            core = Path(temp).resolve() / CORE
            shutil.copytree(SKILLS / CORE, core, ignore=shutil.ignore_patterns("__pycache__"))
            names = [p.stem for p in (core / "scripts").glob("*.py")]
            code = f"import sys; sys.path.insert(0, {str(core / 'scripts')!r}); [__import__(n) for n in {names!r}]"
            result = subprocess.run([sys.executable, "-B", "-I", "-c", code], capture_output=True, text=True, cwd=core)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_links_to_sections_exist(self):
        for package in (CORE, *COMMANDS):
            for page in (SKILLS / package).glob("references/*.md"):
                for target, anchor in re.findall(r"\]\(([\w.-]+\.md)#([\w-]+)\)", page.read_text()):
                    headings = re.findall(r"^#+ (.+)$", (page.parent / target).read_text(), re.M)
                    self.assertIn(anchor, [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings], page)


if __name__ == "__main__":
    unittest.main()
