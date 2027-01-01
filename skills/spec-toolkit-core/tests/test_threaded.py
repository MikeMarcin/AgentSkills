"""Exercise the actual forwarder, board, Git worktrees and T3 CLI boundary offline."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

from project_fixtures import git
import test_spec_names as names

# These launchers are private to the temporary test PATH. No host or model calls.
MASK = """
import json, sys
if sys.argv[1] == 'capabilities':
    data = dict(workflow=dict(readiness='workflow_readiness_v1', native_roles=True,
                              requirement_profiles='workflow_requirement_profiles_v1'))
else:
    assert 'spec-toolkit-core=threaded' in sys.argv
    root = sys.argv[sys.argv.index('--project')+1]
    ready = dict(skill='spec-toolkit-core', workflow='declared', selected_profile='threaded', complete=True)
    data = dict(readiness='ready_pinned', scope_readiness=[dict(root=root, workflow='complete')],
                workflow_readiness=[dict(root=root, skills=[ready])])
print(json.dumps(dict(ok=True, data=data)))
"""

T3 = """
from pathlib import Path
import json, os, sys, subprocess
args = sys.argv[1:]
if '--help' in args:
    print('--worktree --branch --messages --json')
    sys.exit()
assert args[0] == 'thread' and '--json' in args
directory = Path(__file__).parent
mode = os.environ['FIXTURE_RESULT']
if args[1] == 'start':
    assert Path(args[2]) == Path.cwd() and args[3] == '-'
    packet = json.loads(sys.stdin.read().splitlines()[-1])
    branch = args[args.index('--branch')+1]
    base = args[args.index('--worktree')+1]
    assert branch == packet['worker_branch'] and base == packet['base']
    token = packet['dispatch']
    worker = directory / token
    subprocess.run(['git', 'worktree', 'add', '-q', '-b', branch, str(worker), base], check=True)
    assert (worker / packet['card']).is_file()
    thread = dict(threadId=token, projectId='project', runId='run-'+token)
    (directory / (token+'.json')).write_text(json.dumps(dict(packet=packet, thread=thread)))
    if mode == 'lost':
        sys.exit(1)
    print(json.dumps(thread))
else:
    assert args[1] == 'show'
    token = args[2]
    saved = json.loads((directory / (token+'.json')).read_text())
    packet, thread = saved['packet'], saved['thread']
    worker = directory / token
    output = dict(id=packet['id'], dispatch=token, base=packet['base'], state=mode,
                  checks={'header':'read the first line'}, detail='fixture', quiescent=True)
    if mode == 'stale':
        output.update(state='ready', dispatch='another-dispatch')
    if mode == 'extra':
        output.update(state='ready')
        (worker / 'outside.txt').write_text('extra')
    if mode == 'ready' and not (worker / packet['paths'][0]).exists():
        (worker / packet['paths'][0]).write_text('name,age')
    thread.update(status='running' if mode=='running' else 'completed', latestRunId=thread['runId'],
                  parentThreadId=None, relationshipToParent=None, activeRunId=None, pendingRequestCount=0,
                  branch=packet['worker_branch'], worktreePath=str(worker), providerInstanceId='codex', model='fixture')
    if mode == 'host-error':
        thread.update(status='failed')
    message = dict(role='assistant', runId=thread['runId'], text=json.dumps(output))
    print(json.dumps(dict(thread=thread, messages=[message], error=None)))
"""


@unittest.skipIf(os.name == 'nt', 'POSIX executable fixture')
class Threaded(unittest.TestCase):
    write = names.Names.write
    save = names.Names.save
    resolve = names.Names.resolve
    link = names.Names.link
    run_helper = names.Names.run_helper

    def setUp(self):
        names.Names.setUp(self)
        self.bin = self.base / 'fixtures'
        self.bin.mkdir()
        self.write(self.bin / 'mask.py', MASK)
        self.write(self.bin / 't3', '#!' + sys.executable + '\n' + T3)
        (self.bin / 't3').chmod(0o700)
        self.env = dict(os.environ, MASK_PROGRAM=str(self.bin / 'mask.py'),
                        PATH=str(self.bin) + os.pathsep + os.environ['PATH'], PYTHONDONTWRITEBYTECODE='1')
        self.assertEqual(shutil.which('t3', path=self.env['PATH']), str(self.bin / 't3'))
        self.root = self.roots[0]
        for root in self.roots:
            self.link(root, 'implement-spec')
            self.assertIn('--strategy threaded', (root / '.agents/skills/implement-spec/SKILL.md').read_text())
            self.write(root / '.gitignore', '.agents/\n')
            self.write(root / 'docs/export.md', 'Include headers.\n')
            config = root / '.mask/skill-config/implement-rfc/project.json'
            data = json.loads(config.read_text())
            data['bookkeeping'] = dict(deferring_lanes=['00-inbox', '10-backlog', '50-blocked'],
                                       parked_on=['human-review'], blocked_by_forbidden_prefixes=[],
                                       link_roots=['docs'], protected_globs=[], editable_globs=[])
            self.write(config, json.dumps(data))
            self.write(root / 'docs/issues/NEXT_ID', 'ONE-0010\n')
            template = (root / 'docs/issues/20-ready/ONE-0001-demo.md').read_text()
            for n, lane, status, extra in [
                    (2, '20-ready', 'Ready', ''), (3, '10-backlog', 'Backlog', ''),
                    (4, '50-blocked', 'Blocked', 'blocked_by: missing-tool\n'),
                    (5, '30-in-progress', 'In Progress', ''), (6, '20-ready', 'Ready', 'owner: someone\n'),
                    (7, '20-ready', 'Ready', 'external_depends_on: ["other:EXT-0001"]\n')]:
                text = template.replace('ONE-0001', f'ONE-000{n}').replace('status: "Ready"', extra + 'status: ' + status)
                if n == 3:
                    text = text.replace('depends_on: []', 'depends_on: ["ONE-0001"]')
                self.write(root / f'docs/issues/{lane}/ONE-000{n}-demo.md', text)
            git(root, 'add', '--', '.gitignore', 'docs', '.mask')
            git(root, 'commit', '-m', 'Fixture board')
        self.order = self.base / 'order.json'
        self.selection = self.base / 'selection.json'
        self.order_data = dict(spec='docs/export.md', base=git(self.root, 'rev-parse', 'HEAD'),
                               change='Include headers', cards={f'ONE-000{n}': dict(paths=[f'{n}.csv'], checks=['header'])
                                                                for n in range(1, 8)})
        self.write(self.order, json.dumps(self.order_data))
        scripts = self.resolve(self.root, 'implement-spec') / 'scripts'
        result = subprocess.check_output([sys.executable, '-B', scripts / 'execution_strategy.py', 'resolve',
                                          '--strategy', 'threaded', '--json'], cwd=self.base, text=True)
        self.assertEqual(json.loads(result)['topology_id'], 'threaded')
        self.write(self.selection, result)

    def step(self, action, number=1, *, mode='ready', code=0, root=None, launch=True):
        root = root or self.root
        cli = self.resolve(root, 'implement-spec') / 'scripts/threaded.py'
        command = [sys.executable, '-B', cli, '--repo-root', root, action]
        if action != 'plan':
            command.extend(['--card', f'ONE-000{number}'])
        if action in ('plan', 'dispatch'):
            command.extend(['--order', self.order])
        if action == 'dispatch':
            command.extend(['--selection', self.selection])
            if launch:
                command.append('--launch-t3')
        if action == 'integrate':
            command.extend(['--acceptance', self.base / 'acceptance.json'])
        p = subprocess.run(command, env=dict(self.env, FIXTURE_RESULT=mode), cwd=self.base,
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return json.loads(p.stdout)

    def board(self, number):
        return self.run_helper(self.root, 'implement-spec', 'issue_board.py', 'inspect', f'ONE-000{number}')['fields']

    def test_independent_threads_candidate_acceptance_and_reentry(self):
        before = git(self.root, 'rev-parse', 'HEAD')
        rows = self.step('plan')['cards']
        self.assertEqual([r['id'] for r in rows if r['eligible']], ['ONE-0001', 'ONE-0002'])
        self.assertEqual(rows[2]['disposition'], 'waiting_dependencies')
        self.step('dispatch', launch=False, code=2)
        self.step('dispatch', 5, code=2)
        self.assertEqual(before, git(self.root, 'rev-parse', 'HEAD'))
        identities = set()
        for n in (1, 2):
            started = self.step('dispatch', n)
            self.assertEqual(self.board(n)['status'], 'In Progress')
            self.assertEqual(self.step('collect', n, mode='running')['state'], 'running')
            self.step('dispatch', 2, code=2)
            result = self.step('collect', n)
            self.assertEqual(result['state'], 'review')
            self.assertEqual(started['threadId'], result['threadId'])
            identities.add((result['threadId'], result['worktree']))
            self.assertFalse((self.root / f'{n}.csv').exists())
            self.assertEqual((Path(result['worktree']) / f'{n}.csv').read_text(), 'name,age')
            row = dict(criterion='header', outcome='pass', revision='stale',
                       evidence=dict(kind='observation', detail='Read name,age from staged export'))
            decision = dict(approved=True, decision='done', records=[row])
            self.write(self.base / 'acceptance.json', json.dumps(decision))
            self.step('integrate', n, code=2)
            self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), result['base'])
            row['revision'] = result['candidate']
            self.write(self.base / 'acceptance.json', json.dumps(decision))
            self.assertEqual(self.step('integrate', n)['state'], 'done')
            self.assertEqual((self.root / f'{n}.csv').read_text(), 'name,age')
            self.assertEqual(self.board(n)['acceptance'][0]['evidence']['threaded']['runId'], result['runId'])
            self.step('dispatch', n, code=2)
        self.assertEqual(len(identities), 2)
        self.assertEqual(git(self.root, 'status', '--porcelain'), '')
        self.assertEqual(self.board(3)['status'], 'Backlog')
        self.assertEqual(self.run_helper(self.roots[1], 'implement-spec', 'issue_board.py', 'inspect',
                                         'ONE-0001')['fields']['status'], 'Ready')

    def test_ordinary_block_then_independent_work(self):
        self.step('dispatch')
        self.assertEqual(self.step('collect', mode='missing-input')['state'], 'blocked')
        self.assertEqual(self.board(1)['blocked_by'], 'missing-input')
        self.step('dispatch', code=2)
        self.assertEqual(self.step('dispatch', 2)['state'], 'running')
        self.assertEqual(self.step('collect', 2, mode='missing-tool')['state'], 'blocked')
        self.assertEqual(self.step('plan')['pending'], {})

    def test_synthetic_hold_survives_restart_and_scope_change(self):
        self.step('dispatch')
        result = self.step('collect', mode='safety-restricted', code=1)
        self.assertEqual(result['state'], 'safety-review')
        self.assertEqual(self.board(1)['blocked_by'], 'safety-review')
        del self.order_data['cards']['ONE-0001']
        self.write(self.order, json.dumps(self.order_data))
        self.assertFalse(any(row['eligible'] for row in self.step('plan')['cards']))
        self.step('dispatch', 2, code=2)
        self.assertEqual(len(list(self.bin.glob('*.json'))), 1)
        # A second checkout sharing Git metadata cannot bypass the hold.
        sibling = self.base / 'sibling'
        git(self.root, 'worktree', 'add', '-b', 'sibling', str(sibling), self.order_data['base'])
        (sibling / '.agents/skills').mkdir(parents=True)
        self.link(sibling, 'implement-spec', 'spec-toolkit-core')
        self.assertEqual(self.step('plan', root=sibling)['pending'], {'ONE-0001': 'safety-review'})
        self.step('dispatch', 2, root=sibling, code=2)

    def test_unknown_host_failure_holds_other_work(self):
        self.step('dispatch')
        self.assertEqual(self.step('collect', mode='host-error', code=1)['state'], 'host-review')
        self.step('dispatch', 2, code=2)
        self.assertEqual(self.board(1)['blocked_by'], 'host-review')

    def test_lost_reply_never_restarts(self):
        self.step('dispatch', mode='lost', code=2)
        self.assertEqual(self.step('plan')['pending'], {'ONE-0001':'launching'})
        for n in (1, 2):
            self.step('dispatch', n, code=2)
        self.assertEqual(len(list(self.bin.glob('*.json'))), 1)

    def test_stale_or_out_of_scope_returns_cannot_integrate(self):
        self.step('dispatch')
        self.step('collect', mode='stale', code=2)
        self.step('collect', mode='extra', code=2)
        self.step('dispatch', 2, code=2)
        self.assertEqual(self.board(1)['status'], 'In Progress')
        self.assertFalse((self.root / 'outside.txt').exists())
        self.assertEqual(self.step('safety-stop', code=1)['state'], 'safety-review')
        self.assertEqual(self.board(1)['blocked_by'], 'safety-review')

    def test_adopted_projection_and_second_consumer(self):
        root = self.roots[1]
        self.run_helper(root, 'implement-spec', 'milestone_plan.py', 'adopt',
                        '--source-root', self.source, '--id-map', 'map.json')
        git(root, 'add', '--', 'docs')
        git(root, 'commit', '-m', 'Adopt whole-card group')
        self.order_data['base'] = git(root, 'rev-parse', 'HEAD')
        self.order_data['cards'] = {'ONE-0001': self.order_data['cards']['ONE-0001']}
        self.write(self.order, json.dumps(self.order_data))
        self.step('dispatch', root=root, code=2)
        self.order_data['milestone'] = 'usable'
        self.write(self.order, json.dumps(self.order_data))
        result = self.step('dispatch', root=root)
        self.assertEqual(result['project'], 'two')
        self.assertEqual(result['packet']['binding']['projection'], [{'issue': 'ONE-0001'}])
        self.assertEqual(result['packet']['binding']['exit_criteria'][0]['text'], 'Public path works')
        self.assertEqual(self.step('collect', root=root)['state'], 'review')
        self.assertEqual(self.board(1)['status'], 'Ready')

    def test_reject_spec_drift_and_dirty_or_unsafe_scope_before_claim(self):
        self.order_data['cards']['ONE-0001']['paths'] = ['../outside.txt']
        self.write(self.order, json.dumps(self.order_data))
        self.step('dispatch', code=2)
        self.order_data['cards']['ONE-0001']['paths'] = ['1.csv']
        self.write(self.order, json.dumps(self.order_data))
        self.write(self.root / 'docs/export.md', 'Different header.\n')
        self.step('dispatch', code=2)
        git(self.root, 'commit', '-am', 'Spec changed')
        self.step('dispatch', code=2)
        self.assertEqual(self.board(1)['status'], 'Ready')
        self.assertFalse(list(self.bin.glob('*.json')))
