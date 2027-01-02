#!/usr/bin/env python3
"""Check that a spec package is complete, and list its work in order. Never edits."""
import argparse
import json
from pathlib import Path
import sys

import board_model as board
from milestone_plan_contract import load_json, render, validate_plan
import spec_links

PLAN = 'milestone-plan.json'


def matters(folder, problems):
    """Read the front matter of each page in a folder as {id: (page, fields)}."""
    found = {}
    for path in sorted(folder.glob('*.md')):
        name = f'{folder.name}/{path.name}'
        try:
            fields = board.parse_matter(path.read_bytes(), path).values
        except board.BoardError as error:
            problems.append(f'{name}: {error.diagnostic.field}: {error.diagnostic.reason}')
            continue
        key = fields.get('id')
        if not isinstance(key, str) or not path.name.startswith(key):
            problems.append(f'{name}: its id and its file name differ')
        elif key in found:
            problems.append(f'{name}: {key} is used twice')
        else:
            found[key] = (name, fields)
    return found


def pages(pack, source, base, problems, notes):
    """The checks each proposed page adds, changes or drops, and whether the live page moved on."""
    found = {}
    for path in sorted(p for p in (pack / 'spec').rglob('*') if p.is_file()):
        name = path.relative_to(pack / 'spec').as_posix()
        proposed = path.read_text('utf-8')
        before, live = (spec_links.at(source, revision, name) for revision in (base, None))
        old = spec_links.definitions((before or b'').decode('utf-8', 'replace'))
        new = spec_links.definitions(proposed)
        problems.extend(f'spec/{name}: {check} is defined {len(rows)} times' for check, rows in new.items() if len(rows) > 1)
        changed = [c for c, rows in new.items() if [r['text'] for r in rows] != [r['text'] for r in old.get(c, [])]]
        dropped = [c for c in old if c not in new]
        found[name] = {'text': proposed, 'changed': changed, 'dropped': dropped, 'new': before is None}
        if live != before:
            notes.append(f'{name} changed in the repository after the base. Compare the two before you use this text')
        if before is not None and proposed.encode() == before:
            problems.append(f'spec/{name}: same as the base, so it proposes nothing')
        elif not new:
            problems.append(f'spec/{name}: has no named checks, so nothing shows when it holds')
        elif not changed and not dropped:
            notes.append(f'spec/{name}: the text changes but no check does. Make sure that no promise is left without one')
        notes.extend(f'spec/{name}: {c} is dropped. An RFC has to say what its callers do instead' for c in dropped)
    return found


def in_order(issues, plan, problems):
    """Issues by stage and then by what they depend on."""
    stages = {}
    for index, stage in enumerate(plan['milestones'] if plan else []):
        for work in stage['work']:
            for key, fields in issues.items():
                if key == work.get('issue') or work.get('rfc') in fields['rfcs']:
                    stages.setdefault(key, index)
    left, done = sorted(issues, key=lambda key: (stages.get(key, len(issues)), key)), []
    while left:
        ready = next((k for k in left if not set(issues[k]['depends_on']) & set(left)), None)
        if ready is None:
            problems.append('these issues wait for each other: ' + ', '.join(left))
            return done + left
        left.remove(ready)
        done.append(ready)
    return done


def check(pack, source):
    problems, notes = [], []
    readme = pack / 'README.md'
    text = readme.read_text('utf-8') if readme.is_file() else ''
    try:
        base = board.parse_matter(text.encode(), readme).values.get('base')
    except board.BoardError:
        base = None
    if not (pack / 'spec').is_dir():
        base = None
    elif not isinstance(base, str) or spec_links.git(source, 'cat-file', '-e', base + '^{commit}').returncode:
        problems.append('README.md: its front matter needs `base`, the product commit that the pages were written against')
        base = None
    specs = pages(pack, source, base, problems, notes) if base else {}
    rfcs, cards = matters(pack / 'rfcs', problems), matters(pack / 'issues', problems)
    if not rfcs:
        problems.append('rfcs/: a package needs at least one RFC')

    delivered, issues = {}, {}
    for key, (where, fields) in cards.items():
        errors = board.schema_errors(fields, Path(where), {})
        problems.extend(map(str, errors))
        lists = {name: fields[name] if isinstance(fields.get(name), list) else [] for name in ('rfcs', 'depends_on')}
        fields = issues[key] = {**fields, **lists}
        if not set(fields['rfcs']) & rfcs.keys():
            problems.append(f'{where}: belongs to none of the RFCs here')
        problems.extend(f'{where}: depends on {d}, which is not here' for d in fields['depends_on'] if d not in cards)
        try:
            linked = spec_links.links(fields.get('metadata') or {})
        except ValueError as error:
            problems.append(f'{where}: {error}')
            continue
        for path, names in linked.items():
            live = spec_links.at(source, None, path)
            page = specs[path]['text'] if path in specs else live.decode('utf-8', 'replace') if live else None
            if page is None:
                problems.append(f'{where}: {path} is in neither the package nor the repository')
                continue
            for name, row in spec_links.resolve(page, names).items():
                if 'problem' in row:
                    problems.append(f"{where}: {path} {name} is {row['problem']}")
                delivered.setdefault((path, name), []).append(key)
    problems.extend(f'{where}: has no issue' for key, (where, _) in rfcs.items()
                    if not any(key in issue['rfcs'] for issue in issues.values()))
    problems.extend(f'{path} {name}: no issue delivers it' for path, page in specs.items()
                    for name in page['changed'] if (path, name) not in delivered)

    plan, file = None, pack / PLAN
    if file.is_file():
        try:
            plan = load_json(file.resolve())
            errors = validate_plan(plan, {'issues': issues, 'rfcs': list(rfcs)})
            view = pack / 'MILESTONES.md'
            if not errors and (not view.is_file() or view.read_text('utf-8') != render(plan)):
                errors.append('MILESTONES.md is missing or older than the plan')
            if not errors:
                planned = {w.get('issue', w.get('rfc')) for stage in plan['milestones'] for w in stage['work']}
                errors += [f'{PLAN}: {k} is in no stage' for k, i in issues.items() if not planned & {k, *i['rfcs']}]
        except (ValueError, TypeError) as error:
            errors = [f'{PLAN}: {error}']
        problems.extend(errors)
        plan = None if errors else plan
        if f']({PLAN})' not in text:
            problems.append(f'README.md: link to {PLAN}, or the import will miss it')
    elif len(rfcs) > 1:
        problems.append(f'{PLAN}: needed with more than one RFC')

    work = [{'issue': key, 'title': issues[key].get('title'), 'rfcs': issues[key]['rfcs'], 'after': issues[key]['depends_on'],
             'checks': [f'{path} {name}' for (path, name), keys in delivered.items() if key in keys]}
            for key in in_order(issues, plan, problems)]
    return {'state': 'incomplete' if problems else 'complete', 'base': base, 'problems': problems, 'notes': notes,
            'specs': {path: {k: v for k, v in page.items() if k != 'text'} for path, page in specs.items()}, 'work': work}


def describe(result):
    lines = [result['state'] + (f", written against {result['base'][:12]}" if result['base'] else '')]
    lines += ['  problem: ' + p for p in result['problems']] + ['  note: ' + n for n in result['notes']]
    for number, row in enumerate(result['work'], 1):
        after = ', after ' + ', '.join(row['after']) if row['after'] else ''
        lines.append(f"{number}. {row['issue']} {row['title']} ({', '.join(row['rfcs']) or 'no RFC'}{after}): "
                     + (', '.join(row['checks']) or 'no check of a spec'))
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('check',))
    parser.add_argument('package', type=Path)
    parser.add_argument('--repo-root', type=Path, required=True, help='The product checkout')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    try:
        root = spec_links.git(args.repo_root.expanduser(), 'rev-parse', '--show-toplevel')
        if root.returncode:
            raise ValueError(f'{args.repo_root} is not a Git checkout')
        source = Path(root.stdout.decode().strip())
        pack = args.package.expanduser().resolve()
        if not pack.is_dir():
            raise ValueError(f'{pack} is not a folder')
        result = check(pack, source)
    except (ValueError, OSError) as error:
        print(json.dumps({'error': str(error)}) if args.json else str(error), file=sys.stdout if args.json else sys.stderr)
        return 1
    print(json.dumps(result) if args.json else describe(result))
    return 2 if result['problems'] else 0


if __name__ == '__main__':
    sys.exit(main())
