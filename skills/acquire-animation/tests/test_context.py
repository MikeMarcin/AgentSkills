"""Run against source links or the two MASK fixture installs."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILLS = Path(__file__).resolve().parents[2]


def exercise(roots, cwd):
    for root in roots:
        (root / "work").mkdir()
        for skill in ("acquire-animation", "refine-animation"):
            config = root / ".mask" / "skill-config" / skill
            config.mkdir(parents=True, exist_ok=True)
            package = root / ".agents" / "skills" / skill
            if not package.is_symlink():
                raise AssertionError("missing package link")
            example = (package / "references/profile.md").read_text().split("```")[1][4:]
            (config / "project.json").write_text(example.replace('"demo"', f'"{root.name}"'))

    for skill in ("acquire-animation", "refine-animation"):
        for root in (*roots, roots[0]):
            linked = root / ".agents" / "skills" / skill
            subprocess.run([sys.executable, "-IB", "-c", """
import importlib, sys
from pathlib import Path
root, package = map(Path, sys.argv[1:])
sys.path.insert(0, str(package / 'scripts'))
module = importlib.import_module(package.name.replace('-', '_'))
assert module.PACKAGE == package.resolve()
p = module.profile(root)
assert p.project == root.name and p.scratch == root / 'work'
config = root / '.mask' / 'skill-config' / package.name / 'project.json'
raw = config.read_bytes()
assert p.fingerprint == module.digest(module.decode(raw))
config.unlink()
try:
    module.profile(root)
except module.Refusal as exc:
    assert str(exc) == 'missing-context'
else:
    raise AssertionError('unscoped fallback')
finally:
    config.write_bytes(raw)
""", root, linked], cwd=cwd, check=True)


class ContextTest(unittest.TestCase):
    def test_linked_consumers(self):
        with tempfile.TemporaryDirectory() as tmp:
            roots = [Path(tmp).resolve() / name for name in ("cedar", "reed")]
            for root in roots:
                links = root / ".agents" / "skills"
                links.mkdir(parents=True)
                for name in ("acquire-animation", "refine-animation"):
                    (links / name).symlink_to(SKILLS / name, target_is_directory=True)
            exercise(roots, tmp)
