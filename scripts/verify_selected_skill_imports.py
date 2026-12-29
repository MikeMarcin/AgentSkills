#!/usr/bin/env python3
"""Exercise committed imports through two disposable public MASK consumers."""
import argparse
import json
import os
import runpy
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mask-program', type=Path, required=True)
    parser.add_argument('--source-revision', help='Exact committed source candidate (defaults to HEAD)')
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1]
    entry = args.mask_program.resolve() / 'mask.py'
    motion = ('acquire-animation', 'refine-animation')
    skills = motion + ('cpp-contracts', 'icon-design', 'manage-agent-skills', 'trellis-image-to-3d',
                       'concept-art-approval-pipeline', 'sprite-sheet-animation-updater')
    if not entry.is_file():
        parser.error('Select the ManageAgentSkills checkout containing mask.py.')

    def git(root, *arguments):
        return subprocess.run(['git', '-C', str(root), *map(str, arguments)],
                              capture_output=True, text=True, check=True).stdout.strip()

    revision = git(source, 'rev-parse', '--verify', (args.source_revision or 'HEAD') + '^{commit}')
    with tempfile.TemporaryDirectory(prefix='mask-selected-imports-') as directory:
        root = Path(directory).resolve()
        project, second, unrelated = (root / name for name in ('project', 'second-consumer', 'unrelated'))
        for path in (project, second, unrelated):
            path.mkdir()
        for consumer in (project, second):
            git(consumer, 'init', '-b', 'main')
        upstream = root / 'AgentSkills.git'
        git(root, 'clone', '--bare', source, upstream)
        git(upstream, 'update-ref', 'refs/heads/main', revision)
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', GIT_TERMINAL_PROMPT='0')

        def mask(*arguments):
            run = subprocess.run([sys.executable, '-B', str(entry), *map(str, arguments),
                                  '--home', str(root / 'machine'), '--json'],
                                 cwd=unrelated, env=environment, capture_output=True, text=True, timeout=90)
            result = json.loads(run.stdout)
            if run.returncode or not result['ok']:
                raise RuntimeError(run.stdout + run.stderr)
            return result

        mask('tap', 'agentskills', upstream, '--ref', 'refs/heads/main')
        mask('tap', 'fetch', 'agentskills')
        catalog = {row['id'] for row in mask('search')['data']['skills']}
        assert set(skills) <= catalog, catalog
        for name in (*motion, 'cpp-contracts', 'icon-design'):
            mask('skill', 'validate', name)
        for consumer in (project, second):
            preview = mask('install', *skills, '--project', consumer, '--dry-run')
            mask('install', *skills, '--project', consumer, '--no-update',
                 '--approve-plan', preview['data']['plan_hash'])
            mask('status', '--project', consumer, '--check')

        context = runpy.run_path(str(project / '.agents/skills/acquire-animation/tests/test_context.py'))
        context['exercise']([project, second], unrelated)
        course = subprocess.run([sys.executable, '-B', str(source / 'scripts/animation_course.py'),
                                 '--skills', str(project / '.agents/skills')], cwd=unrelated,
                                env=environment, check=True, stdout=subprocess.PIPE, text=True)
        print('Installed animation course', json.loads(course.stdout)['package_sha256'])
        for consumer in (project, second):
            checker = consumer / '.agents/skills/cpp-contracts/scripts/cpp_contracts.py'
            assert not (consumer / '.agents/skills/cpp-architecture-rules').exists()
            clause = f'pre(n > {1 if consumer == project else 2})'
            original = f'int f(int n) /*% {clause} */;\n'
            header = consumer / 'example.hpp'
            header.write_text(original)
            shown = subprocess.run([sys.executable, '-B', checker, 'show', header.name],
                                   cwd=consumer, env=environment, check=True, capture_output=True, text=True)
            assert clause in shown.stdout and '/*%' not in shown.stdout and header.read_text() == original
            if driver := environment.get('CPP_CONTRACTS_CXX'):
                unit = consumer / 'test.cpp'
                unit.write_text('#include "example.hpp"\nint f(int n) { return n; }\n'
                                'int main() { return f(1); }\n')
                subprocess.run([sys.executable, '-B', checker, 'run', '--cxx', driver,
                                '--expect-violation', 'example.hpp:1', unit.name],
                               cwd=consumer, env=environment, check=True, timeout=60)
            package = consumer / '.agents/skills/icon-design'
            (consumer / 'beacon.svg').write_bytes((package / 'assets/beacon.svg').read_bytes())
            recipe = consumer / 'icon-design.json'
            recipe.write_text(json.dumps({'source': 'beacon.svg', 'icns': 'beacon.icns'}))
            for flags in ([], ['--check']):
                subprocess.run([sys.executable, '-B', package / 'scripts/icons.py', recipe, *flags],
                               cwd=unrelated, env=environment, check=True)
            assert (consumer / 'beacon.icns').read_bytes().startswith(b'icns')
            assert not (unrelated / 'beacon.icns').exists()
        scripts = (
            project / '.agents/skills/trellis-image-to-3d/tests/test_trellis_client.py',
            project / '.claude/skills/concept-art-approval-pipeline/scripts/test_build_art_review.py',
            second / '.agents/skills/sprite-sheet-animation-updater/tests/test_validate_sprite_sheet.py',
        )
        for script in scripts:
            subprocess.run([sys.executable, '-B', str(script)], cwd=unrelated, env=environment, check=True)
        for consumer in (project, second):
            for adapter in ('.agents', '.claude'):
                for identifier in skills:
                    linked = consumer / adapter / 'skills' / identifier
                    assert linked.is_symlink(), linked
                    # Normal installs resolve locked artifacts, not authoring links.
                    expected = git(source, 'show', f'{revision}:skills/{identifier}/SKILL.md')
                    assert linked.joinpath('SKILL.md').read_text().strip() == expected
        preview = mask('uninstall', 'manage-agent-skills', '--project', project, '--dry-run')
        mask('uninstall', 'manage-agent-skills', '--project', project,
             '--approve-plan', preview['data']['plan_hash'])
        assert not (project / '.agents/skills/manage-agent-skills').exists()
        assert (second / '.agents/skills/manage-agent-skills').is_symlink()
        assert (project / '.agents/skills/trellis-image-to-3d').is_symlink()
        mask('status', '--all', '--check')
        print(f'PASS: source {revision}; public tap/fetch/search/install/status/uninstall; '
              'both adapters and two consumers; offline tool tests; temporary roots removed.')


if __name__ == '__main__':
    main()
