#!/usr/bin/env python3
"""Run the shipped offline tests; optionally include real disposable MASK checks."""
import argparse
import os
import shutil
from pathlib import Path
import subprocess
import sys


def modern_python():
    """An interpreter for packages whose floor is Python 3.13: this one, or one on PATH."""
    if sys.version_info >= (3, 13):
        return sys.executable
    for minor in range(20, 12, -1):
        found = shutil.which(f'python3.{minor}')
        if found:
            return found
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mask-program', type=Path, help='ManageAgentSkills checkout containing mask.py')
    args = parser.parse_args()
    try:
        import jsonschema  # noqa: F401: absence must fail, rather than skip schema tests
    except ImportError:
        parser.error('Install requirements-dev.txt before running the test suite.')
    root = Path(__file__).resolve().parents[1]
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    if args.mask_program is not None:
        program = args.mask_program.resolve() / 'mask.py'
        if not program.is_file():
            parser.error('--mask-program must name a checkout containing mask.py.')
        environment['MASK_TEST_PROGRAM'] = str(program)
        environment['MASK_PROGRAM'] = str(program.parent)
    modern = modern_python()
    if modern is None:
        print('cpp-architecture-rules needs Python 3.13 or newer: run this driver with one, '
              'or put python3.13 (or newer) on PATH.', file=sys.stderr)
        return 2
    print('Checking skill evaluation coverage and scoring', flush=True)
    result = subprocess.run([sys.executable, '-B', str(root / 'scripts' / 'test_skill_evals.py')],
                            cwd=root, env=environment)
    if result.returncode:
        return result.returncode
    for skill, directory, pattern in (
        ('implement-rfc', 'tests', 'test_*.py'),
        ('agent-docs', 'tests', 'test_*.py'),
        ('improve', 'tests', 'test_*.py'),
        ('remote-station', 'tests', 'test_*.py'),
        ('attended-review', 'tests', 'test_*.py'),
        ('author-rfc', 'tests', 'test_*.py'),
        ('wizard', 'tests', 'test_*.py'),
        ('trellis-image-to-3d', 'tests', 'test_*.py'),
        ('sprite-sheet-animation-updater', 'tests', 'test_*.py'),
        ('clang-split-refactor', 'tests', 'test_*.py'),
        ('cpp-architecture-rules', 'tests', 'test_*.py'),
        ('disk-hygiene', 'tests', 'test_*.py'),
        ('secret-scan', 'tests', 'test_*.py'),
        ('refine-animation', 'tests', 'test_*.py'),
        ('acquire-animation', 'tests', 'test_*.py'),
        ('acquire-audio', 'tests', 'test_*.py'),
        ('concept-art-approval-pipeline', 'scripts', 'test_build_art_review.py'),
    ):
        print(f'Testing {skill}', flush=True)
        python = modern if skill == 'cpp-architecture-rules' else sys.executable
        result = subprocess.run([python, '-B', '-m', 'unittest', 'discover',
                                 '-s', str(root / 'skills' / skill / directory), '-p', pattern, '-v'],
                                cwd=root, env=environment)
        if result.returncode:
            return result.returncode
    for check in ('sync_animation.py', 'animation_course.py'):
        result = subprocess.run([sys.executable, '-B', str(root / 'scripts' / check)],
                                cwd=root, env=environment)
        if result.returncode:
            return result.returncode
    print('Checking shared package privacy', flush=True)
    return subprocess.run([sys.executable, '-B', str(root / 'scripts' / 'check_package_privacy.py'),
                           '--root', str(root)], cwd=root, env=environment).returncode


if __name__ == '__main__':
    raise SystemExit(main())
