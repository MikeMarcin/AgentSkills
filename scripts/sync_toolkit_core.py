"""Generate or check the copy of spec-toolkit-core packaged inside implement-rfc."""
import argparse
import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ("schemas", "scripts")


def problems(core, package, write=False):
    """`package` must hold every core file unchanged, and core must work without `package`."""
    sources = [p for folder in FOLDERS for p in sorted((core / folder).iterdir()) if p.is_file()]
    own = {p.stem for p in sources if p.suffix == ".py"}
    foreign = {p.stem for p in (package / "scripts").glob("*.py")} - own
    found = []
    for source in sources:
        name = source.relative_to(core)
        for module in sorted(imports(source) & foreign):
            found.append(f"{name} imports {module}, which belongs to {package.name}")
        target, data = package / name, source.read_bytes()
        if write:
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
    found = problems(ROOT / "spec-toolkit-core", ROOT / "skills/implement-rfc", args.write)
    print("\n".join(found) or "spec-toolkit-core matches the packaged copy")
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
