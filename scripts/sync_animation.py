"""Generate or check the standalone refinement copy of the acquisition contract."""
import argparse
from pathlib import Path

skills = Path(__file__).resolve().parents[1] / "skills"
source = skills / "acquire-animation"
target = skills / "refine-animation"
shared = ["scripts/acquire_animation/receipt.py",
          "references/schema.json", "references/examples.json", "scripts/acquire_animation/exchange.py",
          "references/profile.md", "scripts/acquire_animation/__init__.py"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    for name in shared:
        dest = target / name.replace("acquire_animation", "refine_animation")
        data = (source / name).read_bytes()
        if args.write:
            dest.write_bytes(data)
        if dest.read_bytes() != data:
            raise SystemExit(f"Regenerate {dest.name} with scripts/sync_animation.py --write")


if __name__ == "__main__":
    main()
