import json
from pathlib import Path
import re
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import render_runtime_adapters as renderer
from project_fixtures import CONFIG


class InstructionPaths(unittest.TestCase):
    def test_compact_startup_retains_project_rules(self):
        for path in ('../implement-rfc/SKILL.md', 'references/strategies/coordinator-integrator.md'):
            guide = (ROOT / path).read_text()
            self.assertIn('project_config.py --repo-root ROOT --compact', guide)
            self.assertIn('project.md', guide)
        roles = renderer.validate_roles(json.loads((ROOT / 'config/roles.json').read_text()))
        for name in ('sdd-implementer', 'sdd-integrator'):
            for facts in (CONFIG, dict(CONFIG, _personal_scope=True)):
                prompt = renderer.role_prompt(name, roles[name], {'model': 'fixture', 'effort': 'high'}, facts)
                self.assertIn('project_config.py --repo-root ROOT --compact', prompt)
                self.assertIn('project.md', prompt)
                self.assertNotIn('project.json', prompt)

    def test_plan_first_projection_and_checked_continuation_in_both_hosts(self):
        skill=' '.join((ROOT/'../implement-rfc/SKILL.md').read_text().split())
        self.assertIn('**only the selected recipe entrypoint**',skill)
        recipe=(ROOT/'references/strategies/coordinator-integrator.md').read_text()
        self.assertLess(recipe.index('Before implementation dispatch'),recipe.index('**Dispatched:**'))
        implementer=(ROOT/'references/strategies/coordinator-implementer.md').read_text()
        self.assertIn('milestone_checkpoint.py bind/check',implementer)
        self.assertIn("obligations\nand exits",implementer)
        rules=(ROOT/'references/milestone-plans.md').read_text()
        self.assertIn('same context',rules)
        self.assertIn('Card completion, commits and headings are progress',rules)
        self.assertIn('Required human',rules)
        roles=renderer.validate_roles(json.loads((ROOT/'config/roles.json').read_text()))
        for host_render in (renderer.render_codex_agent,renderer.render_claude_agent):
            for name in ('sdd-integrator','sdd-worker','sdd-worker-deep'):
                rendered=host_render(name,roles[name],{'model':'fixture','effort':'low'},CONFIG,'test')
                if name=='sdd-integrator':
                    self.assertIn('assigned authored plan',rendered)
                    self.assertIn('explicit continue/fresh/wait/stop',rendered)
                    self.assertIn('bound obligations and exit evidence',rendered)
                else:
                    self.assertIn('several named cards',rendered)
                    self.assertIn('Do not independently select unassigned work',rendered)
                    self.assertNotIn('current issue-card slice',rendered)
                    self.assertIn('commit, or push',rendered)
                    self.assertEqual(roles[name]['delegation']['allowed_roles'],[])

    def test_verdicts_go_to_the_integrator_and_resume_has_a_fallback(self):
        recipe=' '.join((ROOT/'references/strategies/coordinator-integrator.md').read_text().split())
        self.assertIn('Record whether this host exposes `SendMessage`',recipe)
        self.assertIn('Do not summarise or interpret the note',recipe)
        self.assertLess(recipe.index('A human verdict is engineering input'),recipe.index('**Closed:**'))
        self.assertIn('otherwise dispatch a fresh integrator',recipe)
        attendance=(ROOT/'references/attendance.md').read_text()
        self.assertIn('it forwards\nthe session id, the event cursor and the candidate ids',attendance)
        self.assertIn('may delegate to `sdd-worker-deep`',attendance)
        handoff=(ROOT/'references/coordination-handoff.md').read_text()
        self.assertIn('## Hosts without SendMessage',handoff)
        self.assertIn('fresh-dispatch-ready',handoff)
        self.assertIn('confirm its children and task commands\nare quiescent',handoff)
        for row in ('continue-milestone','review-request'):
            line=next(l for l in handoff.splitlines() if l.startswith(f'| {row} |'))
            self.assertIn('without `SendMessage`',line)
        compatibility=(ROOT/'references/runtime-compatibility.md').read_text()
        self.assertIn('### Desktop app Code tab observation',compatibility)
        self.assertIn('coordination-handoff.md#hosts-without-sendmessage',compatibility)

    def test_recovery_and_behavioral_acceptance_reach_operation_references(self):
        delegation=(ROOT/'references/delegated-execution.md').read_text()
        handoff=(ROOT/'references/coordination-handoff.md').read_text()
        verification=(ROOT/'references/verification-and-closeout.md').read_text()
        attendance=(ROOT/'references/attendance.md').read_text()
        self.assertIn("assignment's evidence location",handoff)
        self.assertIn("coordination-handoff.md#current-frontier",delegation)
        self.assertIn("coordination-handoff.md#current-frontier",
                      (ROOT/"references/milestone-integration.md").read_text())
        self.assertLess(delegation.index("collect the child's available result"),
                        delegation.index('Resume the same owner'))
        self.assertIn('every unsatisfied obligation',' '.join(delegation.split()))
        self.assertIn('followup_task',handoff)
        self.assertIn('active child from resuming an idle child',handoff)
        self.assertIn('collect its available result and checkpoint/artifact',handoff)
        self.assertIn('terminal observable result',verification)
        self.assertIn('negative control',verification)
        self.assertIn('qualification-guard.md',verification)
        self.assertIn('Before marking each candidate ready',attendance)
        self.assertIn('independent judgeable candidates can proceed',attendance)
        self.assertIn('digest identifies',attendance)

    def test_progress_relay_is_a_disclosed_wake_budget_not_a_status_loop(self):
        recipe=(ROOT/'references/strategies/coordinator-integrator.md').read_text()
        sentence='For an owner-requested visible run, dispatch the integrator in the background and\narm the trail digest within the wake budget in [Progress relay](../progress-relay.md).'
        self.assertIn(sentence,recipe)
        self.assertLess(recipe.index(sentence),recipe.index('**Return ready:**'))
        self.assertLessEqual(len(sentence.encode('utf-8'))+1,250)
        self.assertNotIn('progress_trail',recipe)  # mechanics stay behind the pointer
        relay=(ROOT/'references/progress-relay.md').read_text()
        for phrase in ('## Wake budget','zero relay wakes','`persistent: true`','`TaskStop`',
                       'Hosts without Monitor (Codex)','--since CURSOR','uses no tool',
                       'not a reason to query, message or replace the child','must not background its leaves'):
            self.assertIn(phrase,relay)
        compatibility=(ROOT/'references/runtime-compatibility.md').read_text()
        self.assertIn('### Foreground dispatch and Monitor events (2026-09-11)',compatibility)
        self.assertIn('queue behind a foreground dispatch',compatibility)
        self.assertIn('A background integrator can therefore assign slices',compatibility)

    def test_all_selected_role_branch_links_resolve(self):
        selected=['SKILL.md','references/engineering-contract.md',
                  'references/strategies/coordinator-implementer.md',
                  'references/strategies/coordinator-integrator.md','references/milestone-integration.md',
                  'references/delegated-execution.md','references/verification-and-closeout.md',
                  'references/attendance.md','references/model-routing.md','references/progress-relay.md']
        for rel in selected:
            file=ROOT/rel
            for target in re.findall(r'\]\(([^\s)]+)\)',file.read_text()):
                if '://' in target or target.startswith('#'):
                    continue
                with self.subTest(file=rel,target=target):
                    self.assertTrue((file.parent/target.split('#')[0]).exists())

    def test_integrator_enters_engineering_without_coordinator_loop(self):
        roles=renderer.validate_roles(json.loads((ROOT/'config/roles.json').read_text()))
        self.assertEqual(roles['sdd-integrator']['entrypoint'],'references/milestone-integration.md')
        for name in renderer.LEAF_ROLES:
            self.assertEqual(roles[name]['delegation']['allowed_roles'],[])
            self.assertNotIn('entrypoint',roles[name])
        # Discovery roots are host-specific; an ordinary role does not acquire the
        # coordinator entrypoint just because it can use the shared skill.
        project=CONFIG
        role=roles['sdd-integrator'];route={'model':'fixture','effort':'high'}
        codex=renderer.render_codex_agent('sdd-integrator',role,route,project,'test')
        claude=renderer.render_claude_agent('sdd-integrator',role,route,project,'test')
        self.assertIn('.agents/skills/spec-toolkit-core/references/milestone-integration.md',codex)
        self.assertIn('.claude/skills/spec-toolkit-core/references/milestone-integration.md',claude)
        self.assertNotIn('permissionMode:',claude)


if __name__=='__main__':
    unittest.main()
