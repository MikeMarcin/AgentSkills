#!/usr/bin/env python3
"""Fail when a shared package names a consumer repository or an absolute native path."""
import argparse
from pathlib import Path
import re
import sys

# Packages whose consumers must stay out of the shared payload, with the consumer
# repository names each one must not mention.
CHECKED = {
    "design-spec": ("aito", "qmd"),
    "acquire-animation": ("aito", "athens"),
    "refine-animation": ("aito", "athens"),
    "acquire-audio": ("aito", "athens"),
    "playtest-feedback": ("aito", "athens"),
    "checklist": ("aito", "athens", "betterpullreview", "bpr", "attendedreviewhub", "allthethings",
                  "chessstudybuddy", "findinmedia", "placeofmind"),
    "secret-scan": ("aito", "athens", "betterpullreview", "bpr", "attendedreviewhub", "allthethings",
                    "chessstudybuddy", "findinmedia"),
    "cpp-architecture-rules": ("betterpullreview", "bpr", "mikemarcin"),
    "cpp-contracts": ("aito", "meros", "seme", "mikemarcin"),
    "formal-verification": ("aito", "meros", "snaptrack", "mikemarcin"),
}

NATIVE_PATH = re.compile(
    r"(?<![\w.<>$-])/(?:Users|home|Volumes|mnt|media|private|var|opt|srv|net)/[^\s`'\"]+"
    r"|\b[A-Za-z]:\\[^\s`'\"]+"
    r"|\\\\[\w.-]+\\[^\s`'\"]+"
    r"|\b(?:smb|afp|nfs|file)://[^\s`'\")]+",
)


def findings(package, terms):
    words = re.compile(r"\b(?:%s)\b" % "|".join(map(re.escape, terms)), re.IGNORECASE)
    for path in sorted(p for p in package.rglob("*") if p.is_file()):
        if "__pycache__" in path.parts:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            for pattern, kind in ((words, "consumer name"), (NATIVE_PATH, "native path")):
                match = pattern.search(line)
                if match:
                    yield f"{path}:{number}: {kind}: {match.group(0)}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    problems = [problem for skill, terms in CHECKED.items()
                for problem in findings(args.root / "skills" / skill, terms)]
    for problem in problems:
        print(problem, file=sys.stderr)
    print(f"package privacy: {len(CHECKED)} package(s), {len(problems)} finding(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
