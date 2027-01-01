#!/usr/bin/env python3
"""Run the shipped offline tests; optionally include real disposable MASK checks.

Every suite runs even after one fails. The end of the output names each failure.
"""
import argparse
import os
import shutil
from pathlib import Path
import subprocess
import sys


# `python -m unittest discover` succeeds with no tests before Python 3.12.
DISCOVER = """
import sys, unittest
suite = unittest.defaultTestLoader.discover(sys.argv[1], sys.argv[2])
if not suite.countTestCases():
    sys.exit(f'No tests found: {sys.argv[1]}/{sys.argv[2]}')
sys.exit(not unittest.TextTestRunner(verbosity=2, warnings='default').run(suite).wasSuccessful())
"""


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
    failures = []

    def run(name, *command):
        print(name, flush=True)
        returncode = subprocess.run(command, cwd=root, env=environment).returncode
        if returncode:
            failures.append(f'{name} (exit {returncode})')

    run('Checking skill evaluation coverage and scoring',
        sys.executable, '-B', str(root / 'scripts' / 'test_skill_evals.py'))
    for skill, directory, pattern in (
        ('implement-rfc', 'tests', 'test_*.py'),
        ('agent-docs', 'tests', 'test_*.py'),
        ('improve', 'tests', 'test_*.py'),
        ('attended-review', 'tests', 'test_*.py'),
        ('author-rfc', 'tests', 'test_*.py'),
        ('wizard', 'tests', 'test_*.py'),
        ('trellis-image-to-3d', 'tests', 'test_*.py'),
        ('sprite-sheet-animation-updater', 'tests', 'test_*.py'),
        ('icon-design', 'tests', 'test_*.py'),
        ('clang-split-refactor', 'tests', 'test_*.py'),
        ('cpp-architecture-rules', 'tests', 'test_*.py'),
        ('cpp-contracts', 'tests', 'test_*.py'),
        ('disk-hygiene', 'tests', 'test_*.py'),
        ('secret-scan', 'tests', 'test_*.py'),
        ('refine-animation', 'tests', 'test_*.py'),
        ('acquire-animation', 'tests', 'test_*.py'),
        ('acquire-audio', 'tests', 'test_*.py'),
        ('playtest-feedback', 'tests', 'test_*.py'),
        ('concept-art-approval-pipeline', 'scripts', 'test_build_art_review.py'),
    ):
        python = modern if skill == 'cpp-architecture-rules' else sys.executable
        run(f'Testing {skill}', python, '-B', '-c', DISCOVER, str(root / 'skills' / skill / directory), pattern)
    run('Testing the board service', sys.executable, '-B', '-c', DISCOVER,
        str(root / 'services' / 'board' / 'tests'), 'test_*.py')
    for check in ('sync_toolkit_core.py', 'test_toolkit_core.py', 'sync_cpp_lexer.py',
                  'sync_animation.py', 'animation_course.py'):
        run(f'Running {check}', sys.executable, '-B', str(root / 'scripts' / check))
    run('Checking shared package privacy', sys.executable, '-B',
        str(root / 'scripts' / 'check_package_privacy.py'), '--root', str(root))
    if failures:
        print('\nFailed:', *failures, sep='\n  ', file=sys.stderr)
        return 1
    print('\nEvery suite passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
