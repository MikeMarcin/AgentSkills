#!/usr/bin/env python3
"""Verify the committed spec-toolkit bundle through a disposable public MASK consumer."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mask-program', type=Path, required=True)
    parser.add_argument('--source-revision', help='Exact committed source candidate (defaults to HEAD)')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1]
    program = args.mask_program.resolve()
    def git(root, *words):
        return subprocess.run(['git', '-C', str(root), *map(str, words)], check=True, capture_output=True, text=True).stdout.strip()
    revision = git(source, 'rev-parse', '--verify', (args.source_revision or 'HEAD') + '^{commit}')
    index = json.loads(git(source, 'show', revision + ':mask-source.json'))
    expected = {path.split('/')[1]: '/'.join(path.split('/')[:-1]) for path in git(source, 'ls-tree', '-r', '--name-only', revision, 'skills').splitlines()
                if path.endswith('/SKILL.md') and len(path.split('/')) == 3}
    assert index['packages'] == expected, (index['packages'], expected)
    names = [row['id'] for row in index['bundles']['spec-toolkit']['skills']]
    assert 'rfc' not in index['bundles'] and 'spec-toolkit-core' in names
    with tempfile.TemporaryDirectory(prefix='agentskills-spec-bundle-') as temporary:
        base = Path(temporary).resolve()
        upstream, home, consumer = base / 'AgentSkills.git', base / 'machine', base / 'consumer'
        git(base, 'clone', '--bare', source, upstream)
        git(upstream, 'update-ref', 'refs/heads/main', revision)
        consumer.mkdir()
        git(consumer, 'init', '-b', 'main')
        context = consumer / '.mask/skill-config/implement-rfc'
        context.mkdir(parents=True)
        config = json.loads((source / '.mask/skill-config/implement-rfc/project.json').read_text())
        config.update(project='spec-bundle-fixture', display_name='Spec bundle fixture', origin_repo_name='consumer')
        (context / 'project.json').write_text(json.dumps(config, indent=2) + '\n')
        (context / 'project.md').write_text('# Disposable spec bundle consumer\nOnly local fixture checks are authorized.\n')
        environment = dict(os.environ, MASK_HOME=str(home), PYTHONDONTWRITEBYTECODE='1', GIT_TERMINAL_PROMPT='0')
        commands = []
        def mask(*words):
            run = subprocess.run([sys.executable, '-B', str(program / 'mask.py'), *map(str, words), '--json'],
                                 capture_output=True, text=True, cwd=consumer, env=environment, timeout=90)
            result = json.loads(run.stdout)
            assert run.returncode == 0 and not run.stderr and result['ok'], (words, run.returncode, result, run.stderr)
            commands.append(dict(argv=list(map(str, words)), exit_code=run.returncode))
            return result
        mask('tap', 'agentskills', upstream, '--ref', 'refs/heads/main')
        mask('tap', 'fetch', 'agentskills')
        catalog = mask('search')['data']['skills']
        assert {row['id']: row['path'] for row in catalog} == expected
        validation = mask('skill', 'validate', '--all')
        shown = mask('bundle', 'show', 'agentskills/spec-toolkit')['data']['bundle']
        assert shown['commit'] == revision
        preview = mask('bundle', 'install', 'agentskills/spec-toolkit', '--dry-run')
        assert not (consumer / '.mask.json').exists()
        assert preview['data']['setup']['actions'], preview
        installed = mask('bundle', 'install', 'agentskills/spec-toolkit', '--approve-plan', preview['data']['plan_hash'])
        assert all((consumer / parent / name).is_symlink() for parent in ('.agents/skills', '.claude/skills', '.gemini/skills') for name in names)
        assert (consumer / '.agents/skills.json').is_file()
        assert not (consumer / '.agents/agents.json').exists()
        assert not (consumer / '.gemini/agents').exists()
        assert (consumer / '.agents/agents/sdd-implementer.md').is_file()
        assert {row['id'] for row in json.loads((consumer / '.mask.json').read_text())['skills']} == set(names)
        assert all(row['state'] == 'published' for row in installed['data']['setup']['actions']), installed
        status = mask('status', '--check')
        assert status['data']['healthy']
        registry_before = (home / 'state.json').read_bytes()
        for parent in ('.agents/skills', '.claude/skills'):
            usage = consumer / parent / 'spec-toolkit-core/scripts/usage.py'
            run = subprocess.run([sys.executable, '-B', str(usage), '--mask-projects',
                                  '--mask-python-entrypoint', str(program / 'mask.py'),
                                  '--mask-home', str(home), '--dry-run'], cwd=base,
                                 env=environment, capture_output=True, text=True, timeout=90)
            assert run.returncode == 0, (run.stdout, run.stderr)
            selected = json.loads(run.stdout)['projects']
            assert len(selected) == 1 and selected[0]['available_now'], selected
        assert (home / 'state.json').read_bytes() == registry_before
        assert not mask('bundle', 'install', 'agentskills/spec-toolkit')['changed']
        mask('install', 'grill-me', '--no-update')  # Preserve a separately selected companion.
        removal = mask('bundle', 'uninstall', 'agentskills/spec-toolkit', '--dry-run', '--offline')
        assert set(removal['data']['removed']) == {'agentskills/' + name for name in names if name != 'grill-me'}
        mask('bundle', 'uninstall', 'agentskills/spec-toolkit', '--offline', '--approve-plan', removal['data']['plan_hash'])
        remaining = json.loads((consumer / '.mask.json').read_text())
        assert [row['id'] for row in remaining['skills']] == ['grill-me']
        assert remaining['bundle_state']['bundles'] == {}
        assert all((consumer / parent / 'grill-me').is_symlink() for parent in ('.agents/skills', '.claude/skills'))
        assert all(not (consumer / parent / name).exists() for parent in ('.agents/skills', '.claude/skills') for name in names if name != 'grill-me')
        assert not mask('bundle', 'uninstall', 'agentskills/spec-toolkit', '--offline')['changed']
        reinstall = mask('bundle', 'install', 'agentskills/spec-toolkit', '--dry-run')
        mask('bundle', 'install', 'agentskills/spec-toolkit', '--approve-plan', reinstall['data']['plan_hash'])
        assert all((consumer / parent / name).is_symlink() for parent in ('.agents/skills', '.claude/skills') for name in names)
        assert mask('status', '--check')['data']['healthy']
        # Upgrade a derived fixture revision; the original canonical candidate stays untouched.
        author = base / 'upgrade-author'
        git(base, 'clone', upstream, author)
        git(author, 'config', 'user.name', 'Bundle fixture')
        git(author, 'config', 'user.email', 'bundle-fixture@example.invalid')
        derived = json.loads((author / 'mask-source.json').read_text())
        derived['bundles']['spec-toolkit']['description'] += ' Fixture definition upgrade.'
        (author / 'mask-source.json').write_text(json.dumps(derived, indent=2) + '\n')
        with (author / 'skills/grill-me/SKILL.md').open('a') as stream:
            stream.write('\nDisposable package upgrade fixture.\n')
        git(author, 'add', 'mask-source.json', 'skills/grill-me/SKILL.md')
        git(author, 'commit', '-m', 'Disposable definition and package update')
        derived_revision = git(author, 'rev-parse', 'HEAD')
        git(author, 'push', upstream, 'HEAD:main')
        mask('tap', 'fetch', 'agentskills')
        named_upgrade = mask('bundle', 'upgrade', 'agentskills/spec-toolkit', '--dry-run')
        assert any(row['coordinate'] == 'agentskills/grill-me' and row['before_digest'] != row['after_digest'] for row in named_upgrade['data']['versions'])
        aggregate = mask('upgrade', '--all', '--dry-run', '--no-update')
        assert aggregate['data']['bundle_updates'][0]['definitions'][0]['commit'] == derived_revision
        mask('upgrade', '--all', '--approve-plan', aggregate['data']['plan_hash'], '--no-update')
        assert mask('status', '--check')['data']['healthy']
        assert not mask('bundle', 'upgrade', 'agentskills/spec-toolkit', '--offline')['changed']
        receipt = dict(source_revision=revision, mask_revision=git(program, 'rev-parse', 'HEAD'),
                       bundle=shown, packages_discovered=len(expected), package_validation=validation['ok'],
                       selected=names, workflow_readiness=status['data'].get('workflow_readiness'),
                       setup=[dict(skill=row.get('skill'), action=row.get('action'), state=row['state']) for row in installed['data']['setup']['actions']],
                       healthy=True, uninstall=dict(removed=removal['data']['removed'], preserved='agentskills/grill-me', repeat_noop=True, offline=True), reinstall_healthy=True, upgrade=dict(derived_fixture_revision=derived_revision, changed_member='agentskills/grill-me', named_preview=True, aggregate_definitions=True, healthy=True, repeat_noop=True), host_load='not_verified', platform=sys.platform, commands=commands,
                       fixture_cleanup='TemporaryDirectory removed on completion')
    if args.output:
        args.output.write_text(json.dumps(receipt, indent=2) + '\n')
    print(f"Canonical agentskills/spec-toolkit ready: {len(names)} skills; {len(expected)} packages preserved; reviewed setup published; safe uninstall/reinstall and combined aggregate upgrade passed.")


if __name__ == '__main__':
    main()
