"""Generate or check the copies of spec-toolkit-core that the skills carry."""
import argparse
import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ("schemas", "scripts")
# MASK installs each skill alone, so every skill that uses a shared rule carries it.
REFERENCES = {
    "drafting.md": ("author-rfc", "author-spec"),
    "specs.md": ("implement-issue", "implement-rfc", "implement-spec"),
    "work.md": ("implement-issue", "implement-rfc", "implement-spec"),
}


def problems(core, skills, write=False):
    """Each skill must hold its core files unchanged, and core must work without implement-rfc."""
    package = skills / "implement-rfc"
    sources = [p for folder in FOLDERS for p in sorted((core / folder).iterdir()) if p.is_file()]
    own = {p.stem for p in sources if p.suffix == ".py"}
    foreign = {p.stem for p in (package / "scripts").glob("*.py")} - own
    found = []
    copies = [(source, package) for source in sources]
    references = core / "references"
    for name in sorted({p.name for p in references.iterdir()} ^ REFERENCES.keys()):
        found.append(f"references/{name} is in only one of {core.name} and the list in scripts/sync_toolkit_core.py")
    copies += [(references / name, skills / skill) for name, users in REFERENCES.items() for skill in users
               if (references / name).is_file()]
    for source, package in copies:
        name = source.relative_to(core)
        for module in sorted(imports(source) & foreign):
            found.append(f"{name} imports {module}, which belongs to {package.name}")
        target, data = package / name, source.read_bytes()
        if write:
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(data)
        if not target.is_file() or target.read_bytes() != data:
            found.append(f"{name} differs in {package.name}. Edit it in {core.name}, then run scripts/sync_toolkit_core.py --write")
    return found


def imports(path):
    if path.suffix != ".py":
        return set()
    nodes = list(ast.walk(ast.parse(path.read_bytes())))
    return ({alias.name for n in nodes if isinstance(n, ast.Import) for alias in n.names}
            | {n.module for n in nodes if isinstance(n, ast.ImportFrom) and n.module})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    found = problems(ROOT / "spec-toolkit-core", ROOT / "skills", args.write)
    print("\n".join(found) or "spec-toolkit-core matches the packaged copies")
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
