"""A spec package is complete when every new check has an issue and every issue an RFC."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from project_fixtures import git, init_repo

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
from milestone_plan_contract import render

OLD = '# Export\n\n| Check | Expect |\n| --- | --- |\n| EXP-1 | The file is written. |\n| EXP-2 | It has a header. |\n'
NEW = OLD.replace('It has a header', 'It has a header and a date') + '| EXP-3 | It stops when cancelled. |\n'


class Package(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / 'product'
        init_repo(self.root)
        self.write(self.root / 'docs/export.md', OLD)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-qm', 'Product')
        # A package can be anywhere, such as in another checkout.
        self.pack = Path(temp.name).resolve() / 'export'
        self.readme(git(self.root, 'rev-parse', 'HEAD'))
        self.write(self.pack / 'spec/docs/export.md', NEW)
        for number in (1, 2):
            self.write(self.pack / f'rfcs/RFC-DRAFT-000{number}-part.md', f'---\nid: "RFC-DRAFT-000{number}"\ntitle: "Part"\nstatus: "Proposed"\n---\n\n# Part\n')
        self.issue(1, 1, 'docs/export.md#EXP-2')
        self.issue(2, 2, 'docs/export.md#EXP-3')
        self.plan = {
            'schema': 'implement-rfc.milestone-plan.v1', 'id': 'export',
            'scope': {'rfcs': ['RFC-DRAFT-0001', 'RFC-DRAFT-0002'], 'issues': ['DRAFT-0001', 'DRAFT-0002']},
            'milestones': [
                {'id': name, 'outcome': name, 'work': [{'issue': issue}], 'depends_on': after, 'exit_criteria': ['It works'], 'boundary': name}
                for name, issue, after in (('cancel', 'DRAFT-0002', []), ('header', 'DRAFT-0001', ['cancel']))]}
        self.save_plan()

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def readme(self, base, link='[the plan](milestone-plan.json)'):
        self.write(self.pack / 'README.md', f'---\nbase: "{base}"\n---\n\n# Export\n\n{link}\n')

    def save_plan(self):
        self.write(self.pack / 'milestone-plan.json', json.dumps(self.plan))
        self.write(self.pack / 'MILESTONES.md', render(self.plan))

    def issue(self, number, rfc, spec, *after):
        path = self.pack / f'issues/DRAFT-000{number}-work.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.unlink(missing_ok=True)
        command = [sys.executable, '-B', SCRIPTS / 'draft_issue.py', path, '--title', f'Work {number}', '--scope', 'Scope', '--check', 'Check',
                   '--rfc', f'RFC-DRAFT-000{rfc}', '--id', f'DRAFT-000{number}', '--spec', spec]
        for other in after:
            command += ['--after', other]
        subprocess.run(command, check=True, capture_output=True)
        return path

    def check(self, code=0):
        result = subprocess.run([sys.executable, '-B', SCRIPTS / 'spec_package.py', 'check', self.pack, '--repo-root', self.root, '--json'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def problem(self, text):
        found = self.check(2)
        self.assertEqual(found['state'], 'incomplete')
        self.assertTrue(any(text in p for p in found['problems']), found['problems'])

    def test_complete_package_lists_its_work_in_the_order_of_the_plan(self):
        found = self.check()
        self.assertEqual(found['problems'], [])
        self.assertEqual(found['specs']['docs/export.md']['changed'], ['EXP-2', 'EXP-3'])
        self.assertEqual([(w['issue'], w['checks']) for w in found['work']],
                         [('DRAFT-0002', ['docs/export.md EXP-3']), ('DRAFT-0001', ['docs/export.md EXP-2'])])
        self.assertEqual(git(self.root, 'status', '--porcelain'), '')

    def test_a_check_without_an_issue(self):
        self.issue(2, 2, 'docs/export.md#EXP-1')
        self.problem('docs/export.md EXP-3: no issue delivers it')

    def test_an_rfc_without_an_issue_and_an_issue_without_an_rfc(self):
        self.issue(2, 3, 'docs/export.md#EXP-3')
        self.problem('RFC-DRAFT-0002-part.md: has no issue')
        self.problem('DRAFT-0002-work.md: belongs to none of the RFCs here')

    def test_a_name_that_the_page_does_not_have(self):
        self.issue(2, 2, 'docs/export.md#EXP-3,EXP-9')
        self.problem('EXP-9 is not defined')

    def test_several_rfcs_need_a_plan_that_the_import_can_find(self):
        self.readme(git(self.root, 'rev-parse', 'HEAD'), link='no link')
        self.problem('link to milestone-plan.json')
        (self.pack / 'milestone-plan.json').unlink()
        self.problem('needed with more than one RFC')

    def test_a_plan_that_leaves_an_issue_out_or_has_an_old_view(self):
        self.issue(3, 1, 'docs/export.md#EXP-1')
        self.problem('DRAFT-0003 is in no stage')
        self.write(self.pack / 'MILESTONES.md', 'old')
        self.problem('older than the plan')

    def test_issues_that_wait_for_each_other(self):
        self.issue(1, 1, 'docs/export.md#EXP-2', 'DRAFT-0002')
        self.issue(2, 2, 'docs/export.md#EXP-3', 'DRAFT-0001')
        self.problem('wait for each other')

    def test_the_live_page_moved_on(self):
        self.write(self.root / 'docs/export.md', OLD + '\nA later edit.\n')
        self.assertTrue(any('changed in the repository after the base' in n for n in self.check()['notes']))

    def test_the_base_is_needed_for_pages_only(self):
        self.readme('0' * 40)
        self.problem('needs `base`')
        (self.pack / 'spec/docs/export.md').unlink()
        (self.pack / 'spec/docs').rmdir()
        (self.pack / 'spec').rmdir()
        self.issue(2, 2, 'docs/export.md#EXP-1')
        self.assertEqual(self.check()['state'], 'complete')

    def test_a_page_without_checks_and_a_dropped_check(self):
        self.write(self.pack / 'spec/docs/new.md', '# New\n\nIt is fast.\n')
        self.problem('has no named checks')
        (self.pack / 'spec/docs/new.md').unlink()
        self.write(self.pack / 'spec/docs/export.md', NEW.replace('| EXP-1 | The file is written. |\n', ''))
        self.assertTrue(any('EXP-1 is dropped' in n for n in self.check()['notes']))


if __name__ == '__main__':
    unittest.main()
