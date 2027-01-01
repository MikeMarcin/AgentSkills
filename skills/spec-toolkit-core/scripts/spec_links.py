#!/usr/bin/env python3
"""Find the named checks of a spec, and show what changed in it since work began. Never edits."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import posixpath
import re
import subprocess
import sys
from urllib.parse import unquote

import board_model as board
import project_config

# EXP-3, C09, SRI-12. A name needs a digit, so that ordinary words in bold aren't names.
NAME = re.compile(r'(?=[^\s]*\d)[A-Z][A-Za-z0-9]*(?:[-._][A-Za-z0-9]+)*')
ROW = re.compile(r' {0,3}\|\s*(?:\*\*|`)?(' + NAME.pattern + r')(?:\*\*|`)?\s*\|')
ITEM = re.compile(r'(\s*)[-*+]\s+\*\*(' + NAME.pattern + r')(?=\*\*|[:.)]|\s+[(—–-])')
FENCE = re.compile(r' {0,3}(`{3,}|~{3,})')
LINK = re.compile(r'\]\(\s*<?([^)\s>]+)')


def definitions(text):
    """Map each name to its definitions. Rows and bold items define a check, mentions don't."""
    lines, fence = [], None
    for line in text.splitlines():
        mark = FENCE.match(line)
        if fence:
            if mark and mark[1].startswith(fence) and not line[mark.end():].strip():
                fence = None
            line = None
        elif mark:
            fence, line = mark[1], None
        lines.append(line)
    found = {}
    for index, line in enumerate(lines):
        if line is None:
            continue
        row, item = ROW.match(line), ITEM.match(line)
        if row:
            body, name = [line], row[1]
        elif item:
            body, name, blank = [line], item[2], False
            for following in lines[index + 1:]:
                if following is None or not following.strip():
                    blank = True
                    continue
                inside = len(following) - len(following.lstrip()) > len(item[1])
                starts = re.match(r'\s*(?:[-*+]|\d+[.)])\s|#|\s*\|', following)
                if not inside and (blank or starts):
                    break
                body.append(following)
        else:
            continue
        found.setdefault(name, []).append({'line': index + 1, 'text': '\n'.join(body).strip()})
    return found


def resolve(text, names):
    """The definition of each name, or why there is none to use."""
    found, result = definitions(text), {}
    for name in names:
        rows = found.get(name, [])
        if len(rows) == 1:
            result[name] = rows[0]
        elif rows:
            result[name] = {'problem': 'defined more than once, on lines ' + ', '.join(str(r['line']) for r in rows)}
        else:
            result[name] = {'problem': 'not defined in this file'}
    return result


def local_path(value):
    if (not isinstance(value, str) or not value or value.startswith('/') or '\\' in value or ':' in value
            or any(part in ('', '.', '..', '.git') for part in value.split('/'))):
        raise ValueError(f'a spec link needs a path inside the repository, not {value!r}')
    return value


def links(metadata):
    """Read `metadata.specs` as {path: [check, ...]}. An older `metadata.spec` names no checks."""
    rows = metadata.get('specs', []) if isinstance(metadata, dict) else []
    if not isinstance(rows, list):
        raise ValueError('metadata.specs must be a list')
    result = {}
    for row in rows:
        checks = row.get('checks', []) if isinstance(row, dict) else None
        if (not isinstance(row, dict) or set(row) - {'path', 'checks'} or not isinstance(checks, list)
                or any(not isinstance(c, str) or not NAME.fullmatch(c) for c in checks)):
            raise ValueError('each spec link is {"path": "docs/export.md", "checks": ["EXP-3"]}; checks are optional')
        path = local_path(row.get('path'))
        if path in result or len(set(checks)) != len(checks):
            raise ValueError('name each spec and each of its checks once')
        result[path] = checks
    return result


def parse_link(value):
    """`docs/export.md` or `docs/export.md#EXP-1,EXP-3` from a command line."""
    path, _, names = value.partition('#')
    return {'path': path, **({'checks': names.split(',')} if names else {})}


def git(root, *args):
    return subprocess.run(['git', '-C', str(root), *args], capture_output=True, env=project_config.git_environment())


def at(root, revision, path):
    """The bytes at a revision, or in the working tree without one. None if there is no such file."""
    if revision is None:
        file = Path(root) / path
        return file.read_bytes() if file.is_file() else None
    result = git(root, 'show', f'{revision}:{path}')
    return None if result.returncode else result.stdout


def problems(source, linked):
    """What a reader should know about a new link. Filing doesn't depend on it."""
    found = []
    for path, names in linked.items():
        raw = at(source, None, path)
        if raw is None:
            found.append(f'{path} is not in the product repository')
            continue
        rows = resolve(raw.decode('utf-8', 'replace'), names)
        found.extend(f"{path} {name}: {row['problem']}" for name, row in rows.items() if 'problem' in row)
    return found


def relied_on(path, texts):
    """Local files that a check links to. The rest of its own file is compared anyway."""
    result = []
    for text in texts:
        for target in LINK.findall(text):
            target = unquote(target.partition('#')[0])
            if not target or re.match(r'[A-Za-z][\w+.-]*:|/', target):
                continue
            other = posixpath.normpath(posixpath.join(posixpath.dirname(path), target))
            if other != path and not other.startswith('..') and other not in result:
                result.append(other)
    return result


def cut_off(root, commit):
    """Whether a shallow copy ends here. Git then shows every file as added in this commit."""
    parents = git(root, 'rev-list', '--parents', '-n', '1', commit).stdout.split()[1:]
    return not parents and b'\nparent ' in git(root, 'cat-file', 'commit', commit).stdout.partition(b'\n\n')[0]


def started(tracker, config, card):
    """The commit where work on this card began, or where it was finished. None if Git doesn't show it."""
    lanes = config['lanes']
    log = git(tracker, 'log', '--format=%x00%H', '--name-only', '--diff-filter=A', '--no-renames', '--',
              f"{config['issue_root']}/*/{card.id}-*.md").stdout.decode().split('\0')
    begun = None
    for entry in filter(None, log):
        commit, *names = entry.split()
        lane = names[0].split('/')[-2] if names else None
        if cut_off(tracker, commit):
            return None
        if card.lane == lanes['done'] and lane == lanes['done']:
            return commit
        if lane == lanes['in_progress']:
            begun = commit
        elif lane in (lanes['inbox'], lanes['backlog'], lanes['ready']):
            break  # Work from before the card went back isn't this work.
    return begun


def compare(source, base, before, after=None, also=()):
    """Show every change between `base` and the working tree in the linked specs and what their checks rely on."""
    after = before if after is None else after
    result = {'state': 'unchanged', 'base': base, 'files': [], 'checks': [], 'links': []}
    for path in sorted(set(before) | set(after)):
        if before.get(path) != after.get(path):
            result['links'].append({'path': path, 'was': before.get(path), 'now': after.get(path)})
    known = base is not None and git(source, 'cat-file', '-e', base + '^{commit}').returncode == 0
    if not known:
        result['problem'] = ('the version this work started from is missing' if base else
                             'no starting version is known; pass --base') + ', so whether earlier evidence still applies is unknown'
    texts, files = {}, dict.fromkeys(before)
    for path, names in before.items():
        old, new = at(source, base, path) if known else None, at(source, None, path)
        texts[path] = tuple((raw or b'').decode('utf-8', 'replace') for raw in (old, new))
        was, now = (resolve(text, names) for text in texts[path])
        for name in names:
            row = {'path': path, 'name': name, 'now': now[name].get('text') or now[name]['problem']}
            if known and was[name].get('text') != now[name].get('text'):
                row['was'] = was[name].get('text') or was[name]['problem']
                added = sorted(definitions(texts[path][1]).keys() - definitions(texts[path][0]).keys())
                if 'problem' in now[name] and added:
                    row['new_names'] = added
            result['checks'].append(row)
            files.update(dict.fromkeys(relied_on(path, [r[name].get('text', '') for r in (was, now)])))
    files.update(dict.fromkeys(also))
    for path in files:
        old, new = at(source, base, path) if known else None, at(source, None, path)
        row = {'path': path, 'sha256': hashlib.sha256(new).hexdigest() if new is not None else None}
        if known and old != new:
            if old is None:
                row['change'] = 'not in the earlier version'
            elif new is None:
                row['change'] = 'gone'
                moved = git(source, 'diff', '-M30%', '--name-status', '--diff-filter=R', base).stdout.decode()
                row['moved_to'] = next((r.split('\t')[2] for r in moved.splitlines() if r.split('\t')[1] == path), None)
            else:
                row['change'] = 'edited'
                row['diff'] = '\n'.join(difflib.unified_diff(
                    old.decode('utf-8', 'replace').splitlines(), new.decode('utf-8', 'replace').splitlines(),
                    path + ' at the start', path + ' now', lineterm='', n=2))
        elif new is None:
            row['change'] = 'missing'
        result['files'].append(row)
    unusable = any(c['now'].startswith(('not defined', 'defined more')) for c in result['checks'])
    if not known:
        result['state'] = 'unknown'
    elif result['links'] or unusable or any('change' in row for row in result['files']):
        result['state'] = 'changed'
    # Names exactly what was looked at, so that a later edit needs another look.
    result['reviewed'] = hashlib.sha256(json.dumps(
        [sorted((r['path'], r['sha256']) for r in result['files']), sorted(after.items())]).encode()).hexdigest()[:16]
    return result


def for_card(source, tracker, config, card, *, base=None, also=(), personal=False):
    """Compare for one card. Its original link counts, even if the live card lost it."""
    now = links(card.fields.get('metadata'))
    begun = started(tracker, config, card)
    before = now
    if begun:
        names = git(tracker, 'ls-tree', '-r', '--name-only', begun, '--', config['issue_root']).stdout.decode().splitlines()
        path = next((n for n in names if n.split('/')[-1].startswith(card.id + '-')), None)
        if path:
            before = links(board.parse_matter(at(tracker, begun, path), Path(path)).values.get('metadata'))
    # A private tracker's commits aren't versions of the product.
    result = compare(source, base or (None if personal else begun), before or now, now, also)
    result.update(issue=card.id, finished=card.lane == config['lanes']['done'])
    return result


def require_reviewed(source, tracker, config, card, acceptance, *, base=None, personal=False):
    """Refuse acceptance while a change to the linked spec hasn't been looked at."""
    metadata = card.fields.get('metadata')
    if not (isinstance(metadata, dict) and 'specs' in metadata) and not started(tracker, config, card):
        return
    result = for_card(source, tracker, config, card, base=base, personal=personal)
    if not result['files'] or result['state'] == 'unchanged' or acceptance.get('specs_reviewed') == result['reviewed']:
        return
    raise board.BoardError(card.path, 'specs', 'the linked spec changed or its starting version is unknown. Run '
                           f'spec_links.py compare {card.id}, settle what it shows, then add the specs_reviewed value it prints to the acceptance file')


def describe(result):
    lines = [f"{result.get('issue', 'Spec')}: {result['state']}" + (f" since {result['base'][:12]}" if result['base'] else '')]
    if result.get('finished') and result['state'] != 'unchanged':
        lines.append('This issue is finished. Its result stands for the earlier version only.')
    if 'problem' in result:
        lines.append(result['problem'])
    for row in result['links']:
        lines.append(f"Link to {row['path']}: was {row['was']}, now {row['now']}")
    for row in result['checks']:
        lines.append(f"\n{row['path']} {row['name']}" + (f"\n  was: {row['was']}\n  now: {row['now']}" if 'was' in row else f": {row['now']}"))
        if 'new_names' in row:
            lines.append('  new names in this file: ' + ', '.join(row['new_names']))
    for row in result['files']:
        if 'change' in row:
            lines.append(f"\n{row['path']}: {row['change']}" + (f", moved to {row['moved_to']}" if row.get('moved_to') else ''))
            lines.extend([row['diff']] if 'diff' in row else [])
    if result['state'] != 'unchanged' and not result.get('finished'):
        lines.append(f'\nWhen this is settled, add to the acceptance file: "specs_reviewed": "{result["reviewed"]}"')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo-root', type=Path)
    parser.add_argument('--mode', choices=('project', 'personal'))
    parser.add_argument('--workflow-root', type=Path)
    commands = parser.add_subparsers(dest='command', required=True)
    shown = commands.add_parser('checks', help='Show the named checks of a spec')
    shown.add_argument('path'); shown.add_argument('names', nargs='*'); shown.add_argument('--rev')
    changed = commands.add_parser('compare', help='Show what changed since work began. Exit 2 if anything did')
    changed.add_argument('issue', nargs='?', help='A card. Its link and start come from the tracker')
    changed.add_argument('--spec', action='append', default=[], metavar='PATH[#CHECK,...]', help='Without a card: the spec the work serves')
    changed.add_argument('--base', help='Product revision the work started from, or was last compared with')
    changed.add_argument('--also', action='append', default=[], metavar='PATH', help='Another file the check relies on')
    for sub in (shown, changed):
        sub.add_argument('--json', action='store_true')
    args = parser.parse_args()
    try:
        context = project_config.resolve_context(repo_root=args.repo_root, mode=args.mode, workflow_root=args.workflow_root)
        source = context.source_root
        if args.command == 'checks':
            raw = at(source, args.rev, local_path(args.path))
            if raw is None:
                raise ValueError(f'{args.path} is not in the product repository' + (f' at {args.rev}' if args.rev else ''))
            text = raw.decode('utf-8')
            names = args.names or list(definitions(text))
            rows = resolve(text, names)
            result = {'path': args.path, 'checks': rows}
            code = 2 if any('problem' in r for r in rows.values()) else 0
            plain = '\n'.join(f"{n} (line {r['line']}): {r['text']}" if 'text' in r else f"{n}: {r['problem']}" for n, r in rows.items())
            plain = plain or f'{args.path} has no named checks'
        else:
            if bool(args.issue) == bool(args.spec):
                raise ValueError('name one issue, or pass --spec and --base')
            also = [local_path(p) for p in args.also]
            base = args.base
            if base:
                found = git(source, 'rev-parse', '--verify', '--end-of-options', base + '^{commit}')
                base = base if found.returncode else found.stdout.decode().strip()
            if args.issue:
                cards, _ = board.read_cards(context.workflow_root, context.config)
                if args.issue not in cards:
                    raise ValueError('unknown card ' + args.issue)
                result = for_card(source, context.workflow_root, context.config, cards[args.issue], base=base, also=also,
                                  personal=context.mode == 'personal')
            else:
                result = compare(source, base, links({'specs': [parse_link(s) for s in args.spec]}), also=also)
            code = 0 if result['state'] == 'unchanged' else 2
            plain = describe(result)
    except (ValueError, OSError, project_config.ProjectConfigError) as error:
        result, plain, code = {'error': str(error)}, str(error), 1
    print(json.dumps(result) if args.json else plain, file=sys.stderr if code == 1 and not args.json else sys.stdout)
    return code


if __name__ == '__main__':
    sys.exit(main())
