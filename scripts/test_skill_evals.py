"""Exercise the real catalog and scorer, including negative controls."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import skill_evals as runner


def example_row(request, key):
    row = dict(id=request['id'])
    if request['kind'] != 'task':
        return dict(row, answer=key['answer'])
    checks = [dict(passed=True, evidence='Synthetic grading fixture') for _ in key['assertions']]
    return dict(row, answer='Synthetic response', checks=checks, reads=['SKILL.md'])


class SkillEvals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = runner.catalog()

    def test_whole_catalog_and_blind_export(self):
        all_skills = {p.parent.name for p in (runner.ROOT / 'skills').glob('*/SKILL.md')}
        self.assertEqual({req['skill'] for req, _ in self.cases.values()}, all_skills)
        for req, key in self.cases.values():
            self.assertEqual(req['id'], key['id'])
            self.assertFalse({'answer', 'reason', 'assertions', 'expected_output', 'forbidden_reads'} & req.keys())
            if req['kind'] == 'routing':
                self.assertIn('description:', req['frontmatter'])
                if 'disable-model-invocation: true' in req['frontmatter'] and key['answer']:
                    self.assertIn('$' + req['skill'], req['prompt'])

    def test_missing_and_retired_suites_cannot_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'mask-source.json').write_text(json.dumps({'packages': {'new': 'skills/new'}}))
            with self.assertRaisesRegex(ValueError, 'mismatch'):
                runner.catalog(root)
            (root / 'evals').mkdir()
            (root / 'evals/old.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'old'):
                runner.catalog(root)

    def test_ambiguous_routing_and_incomplete_task_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'mask-source.json').write_text(json.dumps({'packages': {'wizard': 'wizard'}}))
            (root / 'evals').mkdir()
            (root / 'wizard').mkdir()
            (root / 'wizard/SKILL.md').write_text('---\nname: wizard\ndescription: Sample.\n---\n')
            original = json.loads((runner.ROOT / 'evals/wizard.json').read_text())
            for failure in ['repeated prompt', 'assertions']:
                suite = copy.deepcopy(original)
                if failure == 'repeated prompt':
                    suite['should_skip'][0] = suite['should_trigger'][0].upper()
                else:
                    suite['evals'][0]['assertions'] = []
                (root / 'evals/wizard.json').write_text(json.dumps(suite))
                with self.assertRaisesRegex(ValueError, failure):
                    runner.catalog(root)

    def test_score_rejects_missing_duplicate_and_unsubstantiated_grades(self):
        rows = [example_row(*pair) for pair in self.cases.values()]
        self.assertFalse(runner.score(self.cases, rows)['failures'])
        with self.assertRaisesRegex(ValueError, 'missing'):
            runner.score(self.cases, rows[:-1])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            runner.score(self.cases, rows + rows[:1])
        task = next(row for row in rows if 'checks' in row)
        task['checks'][0]['evidence'] = ''
        with self.assertRaisesRegex(ValueError, 'evidence'):
            runner.score(self.cases, rows)

    def test_each_wrong_answer_fails_including_near_misses(self):
        rows = []
        for req, key in self.cases.values():
            row = example_row(req, key)
            if req['kind'] == 'task':
                row['checks'][-1]['passed'] = False
            elif req['kind'] == 'routing':
                row['answer'] = not key['answer']
            else:
                row['answer'] = 'B' if key['answer'] == 'A' else 'A'
            rows.append(row)
        self.assertEqual(len(runner.score(self.cases, rows)['failures']), len(rows))

    def test_cli_keeps_keys_separate_and_distinguishes_failures_from_missing_data(self):
        def cli(*args):
            return subprocess.run([sys.executable, '-B', runner.__file__, *args,
                                   '--skill', 'author-rfc', '--kind', 'decision'],
                                  capture_output=True, text=True)

        case = json.loads(cli('export').stdout)
        key = json.loads(cli('key').stdout)
        self.assertEqual(case['id'], key['id'])
        self.assertNotIn('answer', case)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'result.jsonl'
            row = example_row(case, key)
            path.write_text(json.dumps(row))
            self.assertEqual(cli('score', path).returncode, 0)
            row['answer'] = next(k for k in case['options'] if k != key['answer'])
            path.write_text(json.dumps(row))
            self.assertEqual(cli('score', path).returncode, 1)
            path.write_text('')
            self.assertEqual(cli('score', path).returncode, 2)

    def test_adopted_rfc_resume_fails_if_it_reads_import_guide(self):
        case_id, pair = next((i, pair) for i, pair in self.cases.items()
                             if pair[0]['skill'] == 'implement-rfc'
                             and 'references/import.md' in pair[1].get('forbidden_reads', []))
        cases = {case_id: pair}
        row = example_row(*pair)
        row['reads'].append('references/milestone-plans.md')
        self.assertFalse(runner.score(cases, [row])['failures'])
        for path in ('references/import.md', r'X:\skill\references\import.md'):
            with self.subTest(path=path):
                bad = dict(row, reads=row['reads'] + [path])
                self.assertEqual(runner.score(cases, [bad])['failures'][0]['id'], case_id)


if __name__ == '__main__':
    unittest.main()
