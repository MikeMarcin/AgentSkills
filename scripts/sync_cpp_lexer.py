"""Keep cpp-contracts independently installable with the architecture skill's lexer."""
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    skills = Path(__file__).resolve().parents[1] / "skills"
    data = (skills / "cpp-architecture-rules/scripts/cpp_architecture_rules/lexer.py").read_bytes()
    dest = skills / "cpp-contracts/scripts/lexer.py"
    if args.write:
        dest.write_bytes(data)
    if not dest.is_file() or dest.read_bytes() != data:
        raise SystemExit("Regenerate the standalone lexer with scripts/sync_cpp_lexer.py --write")


if __name__ == "__main__":
    main()
