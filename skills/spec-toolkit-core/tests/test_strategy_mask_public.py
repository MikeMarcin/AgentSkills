"""Real MASK handoff in two disposable consumers; opt in with MASK_TEST_PROGRAM."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from project_fixtures import init_repo, git

SKILL = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.environ.get('MASK_TEST_PROGRAM'), 'explicit local MASK program required')
class StrategyMaskPublicTests(unittest.TestCase):
    def test_canonical_skill_profiles_through_installed_links(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory).resolve(); source=base/'source'; source.mkdir()
            git(source,'init','-b','main');git(source,'config','user.name','fixture');git(source,'config','user.email','fixture@example.invalid')
            shutil.copytree(SKILL,source/'skills/spec-toolkit-core',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
            git(source,'add','skills');git(source,'commit','-m','Canonical candidate')
            remote=base/'tap.git';git(base,'clone','--bare',str(source),str(remote))
            git(source,'remote','add','origin',str(remote))
            env={**os.environ,'MASK_HOME':str(base/'machine'),'PYTHONDONTWRITEBYTECODE':'1'}
            def mask(*args):
                done=subprocess.run([sys.executable,'-B',os.environ['MASK_TEST_PROGRAM'],*map(str,args),'--json'],
                                    env=env,cwd=base,capture_output=True,text=True)
                self.assertEqual(done.stderr,'',done.stderr)
                return json.loads(done.stdout)
            self.assertTrue(mask('tap','fixture',remote,'--checkout',source)['ok'])
            for name in ('one','two'):
                root=base/name;init_repo(root,token=name)
                installed=mask('install','spec-toolkit-core','--project',root,'--no-update')
                self.assertEqual(installed['error']['code'],'confirmation.required',installed)
                preview = mask('install', 'spec-toolkit-core', '--project', root, '--dry-run')
                self.assertTrue(preview['ok'], preview)
                setup = mask('install', 'spec-toolkit-core', '--project', root, '--no-update',
                             '--approve-plan', preview['data']['plan_hash'])
                self.assertTrue(setup['ok'], setup)
                script=root/'.agents/skills/spec-toolkit-core/scripts/workflow_preflight.py'
                self.assertTrue(script.is_file())
                before=(base/'machine/state.json').read_bytes()
                for strategy in ('direct','native','threaded','coordinator-implementer'):
                    done=subprocess.run([sys.executable,'-B',str(script),'--repo-root',str(root),'--mask',os.environ['MASK_TEST_PROGRAM'],
                                         '--strategy',strategy,'--json'],env=env,capture_output=True,text=True)
                    self.assertEqual(done.returncode,0,done.stdout+done.stderr)
                    result=json.loads(done.stdout)
                    self.assertEqual((result['state'], result['host_load']), ('ready', 'not_verified'))
                    if strategy == 'threaded':
                        self.assertEqual(result['host_dispatch']['tool'], 't3 thread start')
                    if strategy == 'coordinator-implementer':
                        roles = {(row['agent'], row['name']): row for row in result['roles']}
                        self.assertEqual(set(roles), {('codex', 'sdd-implementer'),
                                                      ('claude', 'sdd-implementer'),
                                                      ('gemini', 'sdd-implementer')})
                        self.assertTrue(all(row['state'] == 'ok' for row in roles.values()))
                        self.assertEqual(roles[('codex', 'sdd-implementer')]['route'],
                                         {'model': 'gpt-6.2-sol', 'model_reasoning_effort': 'xhigh'})
                        self.assertEqual(roles[('claude', 'sdd-implementer')]['route'],
                                         {'model': 'claude-opus-5-6', 'effort': 'medium'})
                        self.assertEqual(roles[('gemini', 'sdd-implementer')]['route'],
                                         {'model': 'inherit'})
                    else:
                        self.assertEqual(result['roles'], [])
                for agent, tool, file in (
                        ('codex', 'collaboration.spawn_agent', '.codex/agents/sdd-implementer.toml'),
                        ('claude', 'Agent', '.claude/agents/sdd-implementer.md'),
                        ('gemini', 'invoke_subagent', '.agents/agents/sdd-implementer.md')):
                    done = subprocess.run([sys.executable, '-B', str(script), '--repo-root', str(root),
                                           '--mask', os.environ['MASK_TEST_PROGRAM'],
                                           '--strategy', 'coordinator-implementer', '--agent', agent, '--json'],
                                          env=env, capture_output=True, text=True)
                    self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                    result = json.loads(done.stdout)
                    self.assertEqual(result['host_load'], 'not_verified')
                    self.assertEqual((result['host_dispatch']['tool'], result['host_dispatch']['state']),
                                     (tool, 'check_current_session'))
                    self.assertEqual([(row['agent'], row['path']) for row in result['roles']], [(agent, file)])
                    self.assertEqual(len(result['roles'][0]['sha256']), 64)
                selected_roles = mask('status', '--project', root, '--check', '--workflow-profile', 'spec-toolkit-core=planner-worker')
                self.assertTrue(selected_roles['ok'], selected_roles)
                default=mask('status','--project',root,'--check')
                self.assertTrue(default['ok'], default)
                self.assertEqual((base/'machine/state.json').read_bytes(),before)
                self.assertTrue((root/'.codex/agents/sdd-implementer.toml').is_file())
                self.assertTrue((root/'.claude/agents/sdd-implementer.md').is_file())
                self.assertTrue((root/'.agents/agents/sdd-implementer.md').is_file())
                self.assertFalse((root/'.gemini/agents').exists())
                self.assertTrue((root/'.gemini/skills/spec-toolkit-core').is_symlink())
                self.assertTrue((root/'.agents/skills.json').is_file())
                self.assertFalse((root/'.agents/agents.json').exists())
                # A plain invocation selects the direct default, which needs no native role.
                command=[sys.executable,'-B',str(script),'--repo-root',str(root),'--mask',os.environ['MASK_TEST_PROGRAM'],'--json']
                done=subprocess.run(command,env=env,capture_output=True,text=True)
                self.assertEqual(done.returncode,0,done.stdout+done.stderr)
                result=json.loads(done.stdout)
                self.assertEqual(result['selection']['strategy'],'direct')
                self.assertEqual(result['roles'],[])
                self.assertEqual(result['deployment_readiness'],'ready_pinned')
                # Approved local authoring is explicitly unpinned, still observationally ready.
                preview=mask('skill','dev-link','fixture/spec-toolkit-core','--project',root,'--authoring-root',source,'--dry-run')
                self.assertTrue(preview['ok'],preview)
                applied=mask('skill','dev-link','fixture/spec-toolkit-core','--project',root,'--authoring-root',source,
                             '--approve-plan',preview['data']['plan_hash'])
                self.assertTrue(applied['ok'],applied)
                before=(base/'machine/state.json').read_bytes()
                done=subprocess.run(command,env=env,capture_output=True,text=True)
                self.assertEqual(done.returncode,0,done.stdout+done.stderr)
                result=json.loads(done.stdout)
                self.assertEqual(result['state'], 'ready')
                self.assertEqual(result['deployment_readiness'], 'ready_dev_link')
                self.assertEqual(result['roles'],[])
                done=subprocess.run([*command,'--strategy','coordinator-implementer'],env=env,capture_output=True,text=True)
                self.assertEqual(done.returncode,0,done.stdout+done.stderr)
                result=json.loads(done.stdout)
                self.assertEqual(result['deployment_readiness'], 'ready_dev_link')
                self.assertEqual({(row['agent'], row['name']) for row in result['roles']},
                                 {('codex', 'sdd-implementer'), ('claude', 'sdd-implementer'), ('gemini', 'sdd-implementer')})
                self.assertEqual((base/'machine/state.json').read_bytes(),before)
                (root/'.mask/skill-config/implement-rfc/project.md').unlink()
                self.assertFalse(mask('status','--project',root,'--check','--workflow-profile','spec-toolkit-core=direct')['ok'])
