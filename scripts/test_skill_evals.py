"""Exercise the real catalog and scorer, including negative controls."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import skill_evals as runner


def example_row(request, key):
    row = dict(id=request['id'])
    if request['kind'] != 'task':
        return dict(row, answer=key['answer'])
    checks = [dict(passed=True, evidence='Synthetic grading fixture') for _ in key['assertions']]
    reads = ['SKILL.md', *key.get('required_reads', [])]
    return dict(row, answer='Synthetic response', checks=checks, reads=reads)


class SkillEvals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = runner.catalog()
        cls.packages = set(json.loads((runner.ROOT / 'mask-source.json').read_text())['packages'])

    def test_spec_toolkit_extends_every_rfc_binding(self):
        bundles = json.loads((runner.ROOT / 'mask-source.json').read_text())['bundles']
        rfc = bundles['rfc']['skills']
        toolkit = bundles['spec-toolkit']['skills']
        for binding in rfc:
            self.assertIn(binding, toolkit)
        coordinates = {(entry['source'], entry['id']) for entry in toolkit}
        self.assertEqual(len(coordinates), len(toolkit))
        self.assertGreater(len(toolkit), len(rfc))
        self.assertIn(('agentskills', 'design-spec'), coordinates)
        self.assertNotIn('design-spec', {entry['id'] for entry in rfc})
        self.assertIn(('agentskills', 'cpp-contracts'), coordinates)
        self.assertNotIn('cpp-contracts', {entry['id'] for entry in rfc})
        self.assertIn(('agentskills', 'formal-verification'), coordinates)
        self.assertNotIn('formal-verification', {entry['id'] for entry in rfc})
        self.assertIn(('agentskills', 'improve'), coordinates)
        self.assertNotIn(('agentskills', 'improvement'), coordinates)

    def test_whole_catalog_and_blind_export(self):
        all_skills = {p.parent.name for p in (runner.ROOT / 'skills').glob('*/SKILL.md')}
        self.assertEqual({req['skill'] for req, _ in self.cases.values()}, all_skills)
        for req, key in self.cases.values():
            self.assertEqual(req['id'], key['id'])
            self.assertFalse(
                {'answer', 'reason', 'assertions', 'expected_output', 'forbidden_reads', 'required_reads'}
                & req.keys()
            )
            if req['kind'] == 'routing':
                self.assertIn('description:', req['frontmatter'])
                self.assertIn('frontmatter_sha256', req)
                if 'disable-model-invocation: true' in req['frontmatter'] and key['answer']:
                    self.assertIn('$' + req['skill'], req['prompt'])

    def test_missing_and_retired_suites_cannot_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'mask-source.json').write_text(json.dumps({'packages': {'new': 'skills/new'}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'mismatch'):
                runner.catalog(root)
            (root / 'evals').mkdir()
            (root / 'evals/old.json').write_text('{}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'old'):
                runner.catalog(root)

    def test_ambiguous_routing_unknown_keys_and_incomplete_task_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'mask-source.json').write_text(json.dumps({'packages': {'wizard': 'wizard'}}), encoding='utf-8')
            (root / 'evals').mkdir()
            (root / 'wizard').mkdir()
            (root / 'wizard/SKILL.md').write_text('---\nname: wizard\ndescription: Sample.\n---\n', encoding='utf-8')
            original = json.loads((runner.ROOT / 'evals/wizard.json').read_text(encoding='utf-8'))
            # Strip any reference path checks that point at files absent from this minimal fixture.
            for task in original['evals']:
                task.pop('forbidden_reads', None)
                task.pop('required_reads', None)
            for label, mutate, pattern in [
                ('repeated prompt', lambda s: s['should_skip'].__setitem__(0, s['should_trigger'][0].upper()), 'repeated prompt'),
                ('empty assertions', lambda s: s['evals'][0].__setitem__('assertions', []), 'assertions'),
                ('unknown suite key', lambda s: s.__setitem__('extra_key', 1), 'unknown suite keys'),
                ('unknown task key', lambda s: s['evals'][0].__setitem__('bogus', True), 'unknown task keys'),
                ('missing companion', lambda s: s['evals'][0].update(
                    required_reads=['skills/retired/SKILL.md']), 'unknown companion'),
                ('missing companion file', lambda s: s['evals'][0].update(
                    forbidden_reads=['skills/wizard/missing.md']), 'unknown skill file'),
            ]:
                with self.subTest(label=label):
                    suite = copy.deepcopy(original)
                    mutate(suite)
                    (root / 'evals/wizard.json').write_text(json.dumps(suite), encoding='utf-8')
                    with self.assertRaisesRegex(ValueError, pattern):
                        runner.catalog(root)

    def test_strict_frontmatter_and_manual_invocation_parity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'mask-source.json').write_text(json.dumps({'packages': {'demo': 'demo'}}), encoding='utf-8')
            (root / 'evals').mkdir()
            (root / 'demo').mkdir()
            suite = {
                'skill_name': 'demo',
                'should_trigger': ['Run $demo now.', 'Use $demo on this folder.'],
                'should_skip': ['Do something unrelated.', 'Another unrelated task.'],
                'decision': {'prompt': 'Pick one?', 'options': ['A opt', 'B opt', 'C opt'], 'answer': 'A', 'reason': 'Because.'},
                'evals': [
                    {'id': 1, 'prompt': 'Task one', 'expected_output': 'Out 1', 'assertions': ['a1', 'a2', 'a3']},
                    {'id': 2, 'prompt': 'Task two', 'expected_output': 'Out 2', 'assertions': ['b1', 'b2', 'b3']},
                ],
            }
            (root / 'evals/demo.json').write_text(json.dumps(suite), encoding='utf-8')
            # Multi-line folded description rejected
            (root / 'demo/SKILL.md').write_text('---\nname: demo\ndescription: >\n  folded\n---\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'single-line'):
                runner.catalog(root)
            # Name mismatch rejected
            (root / 'demo/SKILL.md').write_text('---\nname: other\ndescription: Ok.\n---\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'frontmatter name'):
                runner.catalog(root)
            # Manual-only SKILL.md without allow_implicit_invocation: false in openai.yaml rejected
            (root / 'demo/SKILL.md').write_text(
                '---\nname: demo\ndescription: Ok.\ndisable-model-invocation: true\n---\n', encoding='utf-8'
            )
            (root / 'demo/agents').mkdir()
            (root / 'demo/agents/openai.yaml').write_text('interface:\n  display_name: "Demo"\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'allow_implicit_invocation: false'):
                runner.catalog(root)

    def test_routing_case_id_is_stable_across_frontmatter_edits(self):
        id1 = runner._case_id('demo', 'routing', 'Same prompt')
        id2 = runner._case_id('demo', 'routing', 'Same prompt')
        self.assertEqual(id1, id2)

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
        result = runner.score(self.cases, rows)
        self.assertEqual(len(result['failures']), len(rows))
        for failure in result['failures']:
            self.assertTrue(failure['reasons'])

    def test_cli_keeps_keys_separate_handles_blank_lines_and_distinguishes_failures(self):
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
            # Blank lines and UTF-8 BOM must be accepted cleanly
            path.write_text('\n' + json.dumps(row) + '\n\n', encoding='utf-8-sig')
            self.assertEqual(cli('score', path).returncode, 0)
            row['answer'] = next(k for k in case['options'] if k != key['answer'])
            path.write_text(json.dumps(row), encoding='utf-8')
            self.assertEqual(cli('score', path).returncode, 1)
            path.write_text('', encoding='utf-8')
            self.assertEqual(cli('score', path).returncode, 2)

    def test_adopted_rfc_resume_forbidden_read_normalization_and_cross_skill_isolation(self):
        case_id, pair = next((i, pair) for i, pair in self.cases.items()
                             if pair[0]['skill'] == 'implement-rfc'
                             and 'references/import.md' in pair[1].get('forbidden_reads', []))
        cases = {case_id: pair}
        all_skills = {req['skill'] for req, _ in self.cases.values()}
        row = example_row(*pair)
        row['reads'].append('references/milestone-plans.md')
        self.assertFalse(runner.score(cases, [row], known_skills=all_skills)['failures'])

        # Empty reads list must be rejected (cannot bypass forbidden_reads)
        with self.assertRaisesRegex(ValueError, 'non-empty'):
            runner.score(cases, [dict(row, reads=[])], known_skills=all_skills)

        # Normalization, casefold, traversal, and Windows paths must all trigger forbidden read
        for path in (
            'references/import.md',
            './references/import.md',
            'references/sub/../import.md',
            'references/IMPORT.md',
            r'X:\skill\references\import.md',
            '/repo/skills/implement-rfc/references/import.md',
        ):
            with self.subTest(path=path):
                bad = dict(row, reads=row['reads'] + [path])
                failures = runner.score(cases, [bad], known_skills=all_skills)['failures']
                self.assertEqual(failures[0]['id'], case_id)
                self.assertTrue(any('forbidden read: references/import.md' in r for r in failures[0]['reasons']))

        # Cross-skill colliding path must NOT falsely trigger another skill's forbidden_reads
        synth_cases = {
            'c1': (
                {'id': 'c1', 'kind': 'task', 'skill': 'pr-tour', 'prompt': 'p'},
                {'id': 'c1', 'assertions': ['a'], 'expected_output': 'o',
                 'forbidden_reads': ['references/setup.md'],
                 'required_reads': ['references/commands.md']},
            )
        }
        good_row = {
            'id': 'c1', 'answer': 'ok',
            'checks': [{'passed': True, 'evidence': 'ok'}],
            'reads': ['SKILL.md', 'references/commands.md',
                      'skills/agent-docs/references/setup.md'],
        }
        self.assertFalse(runner.score(synth_cases, [good_row], known_skills=all_skills)['failures'])
        # Missing required read must fail with reason
        missing_req = dict(good_row, reads=['SKILL.md'])
        failures = runner.score(synth_cases, [missing_req], known_skills=all_skills)['failures']
        self.assertEqual(failures[0]['id'], 'c1')
        self.assertIn('missing required read: references/commands.md', failures[0]['reasons'])

    def test_catalog_routing_export_is_blind_and_scores(self):
        cr = runner.catalog_routing_cases()
        self.assertGreaterEqual(len(cr), 44)
        for req, key in cr.values():
            self.assertNotIn('skill', req)
            self.assertNotIn('answer', req)
            self.assertEqual(len(req['catalog']), len(self.packages))
        passing = [{'id': cid, 'answer': key['answer']} for cid, (_, key) in cr.items()]
        self.assertFalse(runner.score(cr, passing)['failures'])
        failing = [{'id': cid, 'answer': 'none'} for cid in cr]
        self.assertEqual(len(runner.score(cr, failing)['failures']), len(cr))

    def test_bundle_uses_declared_candidates_and_matching_grading_keys(self):
        index = json.loads((runner.ROOT / 'mask-source.json').read_text())
        members = {row['id'] for row in index['bundles']['spec-toolkit']['skills']}

        def cli(*args):
            return subprocess.run([sys.executable, '-B', runner.__file__, *args],
                                  capture_output=True, text=True)

        flags = ['--bundle', 'spec-toolkit']
        self.assertEqual(json.loads(cli('stats', *flags).stdout)['skills'], len(members))
        self.assertEqual(cli('check', '--bundle', 'unknown').returncode, 2)
        self.assertEqual(cli('check', *flags, '--skill', 'author-issue').returncode, 2)
        for kind in ('task', 'catalog-routing'):
            args = [*flags, '--kind', kind]
            prompts = [json.loads(line) for line in cli('export', *args).stdout.splitlines()]
            keys = {row['id']: row for row in map(json.loads, cli('key', *args).stdout.splitlines())}
            self.assertEqual({row['id'] for row in prompts}, set(keys))
            self.assertEqual({row.get('skill') or keys[row['id']]['skill'] for row in prompts}, members)
            for row in prompts:
                self.assertFalse({'answer', 'assertions', 'required_reads'} & row.keys())
                if kind == 'catalog-routing':
                    self.assertNotIn('skill', row)
                    self.assertEqual({entry['name'] for entry in row['catalog']}, members)
            with tempfile.TemporaryDirectory() as tmp:
                results = Path(tmp) / 'results.jsonl'
                results.write_text(''.join(json.dumps(example_row(row, keys[row['id']])) + '\n'
                                           for row in prompts))
                scored = cli('score', str(results), *args)
                self.assertEqual(scored.returncode, 0, scored.stderr + scored.stdout)

    def test_companion_read_must_identify_the_companion(self):
        request = dict(id='card', kind='task', skill='author-spec')
        key = dict(assertions=['one card'], required_reads=['skills/author-issue/SKILL.md'],
                   forbidden_reads=['skills/implement-rfc/references/import.md'])
        row = example_row(request, key)

        def failures(*paths):
            return runner.score({'card': (request, key)}, [dict(row, reads=list(paths))])['failures']

        for path in ('SKILL.md', '/repo/skills/author-spec/SKILL.md', 'skills/author-rfc/SKILL.md'):
            self.assertTrue(failures(path))
        for path in ('skills/author-issue/SKILL.md', '/store/payload/author-issue/SKILL.md',
                     r'C:\repo\.agents\skills\author-issue\SKILL.md'):
            self.assertFalse(failures(path, 'skills/another-skill/references/import.md'))
            self.assertTrue(failures(path, '/store/payload/implement-rfc/references/import.md'))

    def test_routine_cases_fail_if_the_trace_reads_formal_verification(self):
        # This checks the grader on synthetic traces. It says nothing about what a model reads.
        companion = 'skills/formal-verification/SKILL.md'
        guarded = {i: pair for i, pair in self.cases.items()
                   if companion in pair[1].get('forbidden_reads', [])}
        self.assertLessEqual({'design-spec', 'author-spec', 'implement-spec'},
                             {req['skill'] for req, _ in guarded.values()})
        for case_id, pair in guarded.items():
            row = example_row(*pair)
            self.assertFalse(runner.score({case_id: pair}, [row])['failures'])
            for path in (companion, '/consumer/.agents/skills/formal-verification/SKILL.md'):
                failed, = runner.score({case_id: pair}, [dict(row, reads=[*row['reads'], path])])['failures']
                self.assertEqual(failed['reasons'], ['forbidden read: ' + companion])

    def test_stats_action_reports_zero_broken_links(self):
        report = runner.stats()
        self.assertEqual(report['skills'], len(self.packages))
        self.assertEqual(report['broken_links'], [])
        self.assertGreater(report['totals']['skill_md_bytes'], 0)


if __name__ == '__main__':
    unittest.main()
