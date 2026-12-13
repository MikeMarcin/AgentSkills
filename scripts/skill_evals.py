"""Validate, export and score skill evaluations without launching a model."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KINDS = ('routing', 'decision', 'task')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def texts(items, minimum, field):
    require(isinstance(items, list) and len(items) >= minimum and all(map(nonempty, items)),
            f'{field} needs at least {minimum} nonempty strings')
    require(len({s.strip().casefold() for s in items}) == len(items), f'duplicate {field}')


def suite_cases(skill, suite, frontmatter):
    """Yield the material shown to the subject separately from the grading key."""
    require(suite['skill_name'] == skill, 'wrong skill_name')
    for field, trigger in [('should_trigger', True), ('should_skip', False)]:
        texts(suite[field], 2, field)
        for prompt in suite[field]:
            yield dict(kind='routing', prompt=prompt, frontmatter=frontmatter), dict(answer=trigger)

    decision = suite['decision']
    texts(decision['options'], 3, 'options')
    require(len(decision['options']) == 3 and decision['answer'] in ('A', 'B', 'C')
            and nonempty(decision['reason']), 'need choices A/B/C, an answer and a reason')
    yield (dict(kind='decision', prompt=decision['prompt'], options=dict(zip('ABC', decision['options']))),
           dict(answer=decision['answer'], reason=decision['reason']))

    tasks = suite['evals']
    require(isinstance(tasks, list) and len(tasks) >= 2, 'provide at least two work samples')
    seen = set()
    for task in tasks:
        number = task['id']
        require(type(number) is int and number > 0 and number not in seen, 'invalid or repeated task id')
        seen.add(number)
        texts(task['assertions'], 3, f'task {number} assertions')
        require(nonempty(task['expected_output']), f'missing expected output for task {number}')
        key = dict(expected_output=task['expected_output'], assertions=task['assertions'])
        if 'forbidden_reads' in task:
            texts(task['forbidden_reads'], 1, 'forbidden_reads')
            key['forbidden_reads'] = task['forbidden_reads']
        yield dict(kind='task', prompt=task['prompt']), key


def catalog(root=ROOT):
    packages = json.loads((root / 'mask-source.json').read_text())['packages']
    suites = {p.stem: p for p in (root / 'evals').glob('*.json')}
    require(packages and packages.keys() == suites.keys(),
            f'catalog/eval mismatch: {sorted(packages.keys() ^ suites.keys())}')
    cases = {}
    for name, folder in packages.items():
        try:
            source = (root / folder / 'SKILL.md').read_text(encoding='utf-8')
            frontmatter = source.split('---', 2)[1].strip()
            suite = json.loads(suites[name].read_text(encoding='utf-8'))
            prompts = set()
            for request, key in suite_cases(name, suite, frontmatter):
                prompt = request['prompt']
                require(nonempty(prompt), 'empty prompt')
                normalized = ' '.join(prompt.casefold().split())
                require(normalized not in prompts, f'repeated prompt: {prompt}')
                prompts.add(normalized)
                for path in key.get('forbidden_reads', []):
                    require(not Path(path).is_absolute() and '..' not in Path(path).parts
                            and (root / folder / path).is_file(), f'unknown skill file: {path}')
                request['skill'] = name
                # Shuffle by content, independent of the file order and answer positions.
                content = json.dumps(request, sort_keys=True, ensure_ascii=False)
                case_id = sha256(content.encode()).hexdigest()[:16]
                require(case_id not in cases, 'case id collision')
                cases[case_id] = (dict(id=case_id, **request), dict(id=case_id, **key))
        except (ValueError, TypeError, KeyError, IndexError) as error:
            raise ValueError(f'{name}: {error}') from error
    return dict(sorted(cases.items()))


def score(cases, rows):
    seen = set()
    failed = []
    passed = Counter()
    for row in rows:
        case_id = row['id']
        require(case_id in cases and case_id not in seen, f'unknown or duplicate result {case_id}')
        seen.add(case_id)
        request, key = cases[case_id]
        kind = request['kind']
        answer = row['answer']
        if kind == 'task':
            checks = row['checks']
            require(nonempty(answer) and isinstance(checks, list)
                    and len(checks) == len(key['assertions']), f'{case_id}: incomplete graded task')
            for check in checks:
                require(type(check['passed']) is bool and nonempty(check['evidence']),
                        f'{case_id}: each check needs a boolean and evidence')
            ok = all(check['passed'] for check in checks)
            if 'forbidden_reads' in key:
                reads = row.get('reads')
                require(isinstance(reads, list) and all(map(nonempty, reads)),
                        f'{case_id}: supply a list of recorded file reads')
                for path in reads:
                    normalized = Path(path.replace('\\', '/'))
                    if any(normalized.match(p) for p in key['forbidden_reads']):
                        ok = False
        else:
            require((kind == 'routing' and type(answer) is bool)
                    or (kind == 'decision' and answer in request.get('options', {})),
                    f'{case_id}: expected a boolean route or a choice letter')
            ok = answer == key['answer']
        if ok:
            passed[kind] += 1
        else:
            failed.append(dict(skill=request['skill'], kind=kind, id=case_id))
    missing = cases.keys() - seen
    require(not missing, f'missing {len(missing)} results: {sorted(missing)[:3]}')
    return dict(passed=dict(passed), failures=failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('check', 'export', 'key', 'score'))
    parser.add_argument('results', nargs='?', type=Path, help='graded JSONL, for score only')
    parser.add_argument('--skill', help='a single catalog ID')
    parser.add_argument('--kind', choices=KINDS)
    args = parser.parse_args()
    if (args.action == 'score') != bool(args.results):
        parser.error('only score takes a results file')
    try:
        cases = {i: (item, key) for i, (item, key) in catalog().items()
                 if (not args.skill or args.skill == item['skill'])
                 and (not args.kind or args.kind == item['kind'])}
        require(cases, 'no matching skill or cases')
        if args.action in ('export', 'key'):
            for item, key in cases.values():
                print(json.dumps(item if args.action == 'export' else key, ensure_ascii=False))
        else:
            summary = dict(skills=len({item['skill'] for item, _ in cases.values()}),
                           cases=dict(Counter(item['kind'] for item, _ in cases.values())))
            if args.action == 'score':
                with args.results.open(encoding='utf-8') as file:
                    summary.update(score(cases, (json.loads(line) for line in file)))
            print(json.dumps(summary, indent=2))
            return int(bool(summary.get('failures')))
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
