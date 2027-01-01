"""Named checks, and changes to a linked spec during work, through the public scripts."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from project_fixtures import git, init_repo

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / 'scripts'))
import spec_links

SPEC = '''# Export

Every row of the table holds. EXP-1 and EXP-2 cover it.

| Format | Limit |
| --- | --- |
| CSV | 10 |

| Check | Expect |
| --- | --- |
| EXP-1 | Every row of the table above holds. |
| **EXP-2** | The [limits](limits.md) hold. |

- **EXP-3:** The file opens
  in a spreadsheet.
  - On macOS too.

  After a restart as well.
- **EXP-4** Cancelling works.
Lazy last line.

1. EXP-5 is a numbered item.
2. **EXP-6:** So is this.

```
| EXP-1 | an example |
- **EXP-7:** another example
```

**EXP-8** is only bold text, and EXP-1 is mentioned again.
'''


class Definitions(unittest.TestCase):
    def test_rows_and_bold_items_define_a_check_and_mentions_do_not(self):
        found = spec_links.definitions(SPEC)
        self.assertEqual(sorted(found), ['EXP-1', 'EXP-2', 'EXP-3', 'EXP-4'])
        self.assertEqual([len(rows) for rows in found.values()], [1] * 4)
        self.assertEqual(found['EXP-1'][0]['text'], '| EXP-1 | Every row of the table above holds. |')
        item = found['EXP-3'][0]['text']
        for part in ('opens', 'in a spreadsheet.', 'On macOS too.', 'After a restart as well.'):
            self.assertIn(part, item)
        self.assertNotIn('EXP-4', item)
        self.assertIn('Lazy last line.', found['EXP-4'][0]['text'])
        self.assertNotIn('numbered', found['EXP-4'][0]['text'])

    def test_repeated_and_missing_definitions_are_reported_not_chosen(self):
        rows = spec_links.resolve(SPEC + '\n- **EXP-1:** Again.\n', ['EXP-1', 'EXP-5', 'EXP-9'])
        self.assertIn('more than once', rows['EXP-1']['problem'])
        self.assertEqual({rows[n]['problem'] for n in ('EXP-5', 'EXP-9')}, {'not defined in this file'})

    def test_link_shape(self):
        self.assertEqual(spec_links.links({'specs': [{'path': 'a.md', 'checks': ['EXP-1']}, {'path': 'b.md'}]}),
                         {'a.md': ['EXP-1'], 'b.md': []})
        self.assertEqual(spec_links.links({'spec': 'docs/old.md'}), {})
        for bad in ('docs/a.md', [{'path': '../a.md'}], [{'path': '/a.md'}], [{'path': 'a.md', 'checks': 'EXP-1'}],
                    [{'path': 'a.md', 'checks': ['the export']}], [{'path': 'a.md', 'check': ['EXP-1']}],
                    [{'path': 'a.md'}, {'path': 'a.md'}]):
            with self.assertRaises(ValueError, msg=bad):
                spec_links.links({'specs': bad})


class DuringWork(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / 'product'
        facts = init_repo(self.root, token='product', auto_maintenance=False)
        facts['bookkeeping'] = dict(deferring_lanes=['10-backlog'], parked_on=['human-review'], blocked_by_forbidden_prefixes=[],
                                    link_roots=['docs'], protected_globs=[], editable_globs=[])
        self.write('.mask/skill-config/implement-rfc/project.json', json.dumps(facts))
        self.write('docs/issues/NEXT_ID', 'ONE-0010\n')
        self.write('docs/export.md', SPEC)
        self.write('docs/limits.md', 'Ten rows.\n')
        self.card('ONE-0001', {'specs': [{'path': 'docs/export.md', 'checks': ['EXP-1', 'EXP-2']}]})
        self.card('ONE-0002', {'spec': 'docs/export.md'})
        self.commit('Start')
        self.run_script('issue_board', 'claim', 'ONE-0001')

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def card(self, cid, metadata, lane='20-ready', status='Ready'):
        self.write(f'docs/issues/{lane}/{cid}-x.md', f'---\nschema: implement-rfc.card.v1\nid: {cid}\ntitle: Work\nstatus: {status}\n'
                   f'rfcs: []\ndepends_on: []\nmetadata: {json.dumps(metadata)}\n---\n\n# Work\n')

    def commit(self, message):
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-m', message)
        return git(self.root, 'rev-parse', 'HEAD')

    def run_script(self, script, *args, code=0):
        result = subprocess.run([sys.executable, '-B', str(SKILL / f'scripts/{script}.py'), '--repo-root', str(self.root), *map(str, args), '--json'],
                                cwd=self.base, capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def compare(self, *args, code=2):
        return self.run_script('spec_links', 'compare', *(args or ('ONE-0001',)), code=code)

    def finish(self, cid='ONE-0001', code=0, **extra):
        path = self.base / 'acceptance.json'
        record = dict(criterion='AC1', outcome='pass', revision=git(self.root, 'rev-parse', 'HEAD'),
                      evidence=dict(kind='observation', detail='Seen'))
        path.write_text(json.dumps(dict(approved=True, decision='done', records=[record], **extra)))
        return self.run_script('issue_board', 'finish', cid, '--acceptance', path, code=code)

    def test_unchanged_spec_finishes_as_before(self):
        self.write('docs/other.md', 'Unrelated.\n')
        self.commit('Unrelated')
        result = self.compare(code=0)
        self.assertEqual((result['state'], [r['path'] for r in result['files']]), ('unchanged', ['docs/export.md', 'docs/limits.md']))
        self.assertEqual(self.finish()['lane'], '60-done')

    def test_a_table_the_check_relies_on_changes_the_check(self):
        for path, old, new in (('docs/export.md', '| CSV | 10 |', '| CSV | 20 |'), ('docs/limits.md', 'Ten', 'Twenty')):
            with self.subTest(path):
                self.write(path, (self.root / path).read_text().replace(old, new))
                changed = self.compare()  # Uncommitted edits count too.
                self.commit('Change a table')
                self.assertEqual(self.compare()['reviewed'], changed['reviewed'])
                row, = [r for r in changed['files'] if r.get('change') and r['path'] == path]
                self.assertIn('+' + (self.root / path).read_text().splitlines()[0 if path.endswith('limits.md') else 6], row['diff'])
                self.assertFalse(any('was' in c for c in changed['checks']))
                before = git(self.root, 'rev-parse', 'HEAD')
                refused = self.finish(code=1)['errors'][0]
                self.assertEqual(refused['field'], 'specs')
                self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), before)
        # The confirmation fits only what was looked at.
        self.write('docs/limits.md', 'Thirty rows.\n')
        self.commit('Change it again')
        self.finish(code=1, specs_reviewed=changed['reviewed'])
        self.assertEqual(self.finish(specs_reviewed=self.compare()['reviewed'])['lane'], '60-done')

    def test_a_partial_result_can_still_be_parked(self):
        self.write('docs/limits.md', 'Twenty rows.\n')
        self.commit('Change a limit')
        path = self.base / 'pending.json'
        path.write_text(json.dumps(dict(approved=True, decision='human-pending', records=[dict(
            criterion='AC1', outcome='pass', revision='x', evidence=dict(kind='observation', detail='Seen'))])))
        self.assertEqual(self.run_script('issue_board', 'finish', 'ONE-0001', '--acceptance', path)['lane'], '40-parked')
        # Taking it up again doesn't move the starting point past the change.
        self.run_script('issue_board', 'move', 'ONE-0001', '--to', '30-in-progress')
        self.commit('Resume')
        self.assertEqual(self.compare()['state'], 'changed')

    def test_finished_issue_keeps_its_result_for_the_earlier_version(self):
        self.finish()
        card = self.root / 'docs/issues/60-done/ONE-0001-x.md'
        before = card.read_bytes()
        self.assertEqual(self.compare(code=0)['state'], 'unchanged')
        self.write('docs/export.md', SPEC.replace('| CSV | 10 |', '| CSV | 20 |'))
        self.commit('Change the table')
        result = self.compare()
        self.assertTrue(result['finished'])
        self.assertIn('earlier version only', spec_links.describe(result))
        self.assertEqual(card.read_bytes(), before)

    def test_rename_split_move_and_removal_are_shown(self):
        cases = {
            'renamed': lambda: self.write('docs/export.md', SPEC.replace('| EXP-1 |', '| EXP-11 |', 1)),
            'split': lambda: self.write('docs/export.md', SPEC.replace('| EXP-1 | Every', '| EXP-1A | CSV holds. |\n| EXP-1B | Every')),
            'repeated': lambda: self.write('docs/export.md', SPEC + '\n- **EXP-1:** Again.\n'),
            'moved': lambda: git(self.root, 'mv', 'docs/export.md', 'docs/files.md'),
            'removed': lambda: git(self.root, 'rm', '-q', 'docs/export.md'),
            'unlinked': lambda: self.card('ONE-0001', {}, '30-in-progress', 'In Progress'),
        }
        start = git(self.root, 'rev-parse', 'HEAD')
        seen = {}
        for name, change in cases.items():
            change()
            self.commit(name)
            seen[name] = self.compare()
            self.assertEqual(seen[name]['state'], 'changed', name)
            self.finish(code=1)
            git(self.root, 'reset', '-q', '--hard', start)
        first = {name: result['checks'][0] for name, result in seen.items()}
        self.assertEqual(first['renamed']['new_names'], ['EXP-11'])
        self.assertEqual(first['split']['new_names'], ['EXP-1A', 'EXP-1B'])
        self.assertIn('more than once', first['repeated']['now'])
        self.assertEqual(seen['moved']['files'][0]['moved_to'], 'docs/files.md')
        self.assertIsNone(seen['removed']['files'][0]['moved_to'])
        self.assertEqual(seen['unlinked']['links'], [{'path': 'docs/export.md', 'was': ['EXP-1', 'EXP-2'], 'now': None}])

    def test_missing_earlier_version_is_unknown(self):
        result = self.compare('ONE-0001', '--base', 'f' * 40)
        self.assertEqual(result['state'], 'unknown')
        self.assertIn('unknown', result['problem'])
        # A copy without history can't show where the work began.
        self.write('docs/limits.md', 'Twenty rows.\n')
        self.commit('Change a limit')
        copy = self.base / 'copy/product'
        git(self.base, 'clone', '-q', '--depth', '1', 'file://' + str(self.root), str(copy))
        self.root = copy
        result = self.compare()
        self.assertEqual(result['state'], 'unknown')
        self.assertIn('unknown', result['problem'])
        self.finish(code=1)

    def test_work_without_a_card(self):
        base = git(self.root, 'rev-parse', 'HEAD')
        link = ('--spec', 'docs/export.md#EXP-3', '--base', base)
        self.assertEqual(self.compare(*link, code=0)['state'], 'unchanged')
        self.write('docs/limits.md', 'Twenty rows.\n')
        self.assertEqual(self.compare(*link, code=0)['state'], 'unchanged')
        self.assertEqual(self.compare(*link, '--also', 'docs/limits.md')['state'], 'changed')
        self.compare('--spec', '../export.md', '--base', base, code=1)

    def test_an_older_link_claims_no_checks_and_blocks_nothing(self):
        self.write('docs/export.md', 'Rewritten.\n')
        self.commit('Rewrite')
        self.run_script('issue_board', 'claim', 'ONE-0002')
        self.write('docs/export.md', 'Rewritten again.\n')
        self.commit('Rewrite again')
        self.assertEqual(self.compare('ONE-0002', code=0)['checks'], [])
        self.assertEqual(self.finish('ONE-0002')['lane'], '60-done')

    def test_same_name_in_two_files(self):
        self.write('docs/print.md', '- **EXP-1:** The page is portrait.\n')
        for path, words in (('docs/export.md', 'Every row'), ('docs/print.md', 'portrait')):
            rows = self.run_script('spec_links', 'checks', path, 'EXP-1')['checks']
            self.assertIn(words, rows['EXP-1']['text'])
        self.assertEqual(self.run_script('spec_links', 'checks', 'docs/limits.md')['checks'], {})
        self.run_script('spec_links', 'checks', 'docs/export.md', 'EXP-5', code=2)


if __name__ == '__main__':
    unittest.main()
