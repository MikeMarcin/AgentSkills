"""Validate, export, score and measure skill evaluations without launching a model."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import posixpath
import re

ROOT = Path(__file__).resolve().parents[1]
KINDS = ('routing', 'decision', 'task')
EXPORT_KINDS = (*KINDS, 'catalog-routing')
SUITE_KEYS = frozenset({'skill_name', 'should_trigger', 'should_skip', 'decision', 'evals'})
DECISION_KEYS = frozenset({'prompt', 'options', 'answer', 'reason'})
TASK_REQUIRED_KEYS = frozenset({'id', 'prompt', 'expected_output', 'assertions'})
TASK_ALLOWED_KEYS = TASK_REQUIRED_KEYS | frozenset({'forbidden_reads', 'required_reads'})
LINK_RE = re.compile(r'!?\[[^\]]*\]\(([^)]+)\)')
FENCE_RE = re.compile(r'^\s*(`{3,}|~{3,})')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def texts(items, minimum, field):
    require(isinstance(items, list) and len(items) >= minimum and all(map(nonempty, items)),
            f'{field} needs at least {minimum} nonempty strings')
    require(len({s.strip().casefold() for s in items}) == len(items), f'duplicate {field}')


def parse_frontmatter(source, expected_name):
    """Extract and validate YAML frontmatter block from SKILL.md."""
    normalized = source.replace('\r\n', '\n')
    require(normalized.startswith('---\n'), 'SKILL.md must begin with YAML frontmatter (---)')
    rest = normalized[4:]
    closing = re.search(r'(?m)^---[ \t]*$', rest)
    require(closing is not None, 'SKILL.md frontmatter missing closing ---')
    frontmatter = rest[:closing.start()].strip()
    require(bool(frontmatter), 'empty SKILL.md frontmatter')

    fields = {}
    lines = frontmatter.splitlines()
    for idx, line in enumerate(lines):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if line[0] in (' ', '\t'):
            continue
        require(':' in line, f'malformed frontmatter line: {line}')
        key, raw_val = line.split(':', 1)
        key = key.strip()
        val = raw_val.strip()
        if key == 'description':
            require(bool(val) and val not in ('>', '|', '>-', '|-', '>+', '|+'),
                    'description must be a non-empty single-line scalar')
            if idx + 1 < len(lines) and lines[idx + 1][:1] in (' ', '\t'):
                raise ValueError('description must be a single line (no indented continuation)')
        fields[key] = val.strip('"\'')
    require(fields.get('name') == expected_name,
            f"frontmatter name {fields.get('name')!r} != catalog id {expected_name!r}")
    require(nonempty(fields.get('description')), 'frontmatter missing description')
    return frontmatter, fields


def _validate_skill_relpath(root, packages, skill, path, label):
    require(isinstance(path, str) and bool(path.strip()), f'empty {label} path')
    require('\\' not in path and not any(ch in path for ch in '*?[]'),
            f'{label} must be a literal POSIX relative path: {path}')
    p = Path(path)
    if p.parts[:1] == ('skills',):
        require(len(p.parts) >= 3 and p.parts[1] in packages, f'unknown companion in {label}: {path}')
        skill, p = p.parts[1], Path(*p.parts[2:])
    require(not p.is_absolute() and '..' not in p.parts and (root / packages[skill] / p).is_file(),
            f'unknown skill file in {label}: {path}')


def _normalize_read_path(raw_path):
    cleaned = raw_path.strip().replace('\\', '/')
    cleaned = re.sub(r'^[A-Za-z]:', '', cleaned)
    normed = posixpath.normpath(cleaned)
    while normed.startswith('./'):
        normed = normed[2:]
    return normed.lstrip('/').casefold()


def _match_skill_file(raw_read, target_rel, skill_name, known_skills=None):
    """Match a trace path against a skill-relative target without cross-skill collisions."""
    norm_read = _normalize_read_path(raw_read)
    norm_target = _normalize_read_path(target_rel)
    if norm_target.startswith('skills/'):
        # An installed link and a resolved payload share the same package ID.
        package_file = norm_target.removeprefix('skills/')
        return norm_read == package_file or norm_read.endswith('/' + package_file)
    if norm_read == norm_target:
        return True
    suffix = '/' + norm_target
    if not norm_read.endswith(suffix):
        return False
    prefix = norm_read[:-len(suffix)]
    parts = [p for p in prefix.split('/') if p]
    if not parts:
        return True
    parent = parts[-1]
    grandparent = parts[-2] if len(parts) >= 2 else ''
    skill_cf = skill_name.casefold()
    if grandparent == 'skills' and parent != skill_cf:
        return False
    if known_skills and parent in known_skills and parent != skill_cf:
        return False
    return True


def _case_id(skill, kind, prompt, options=None):
    """Stable case ID across frontmatter edits (enables A/B diffing by ID)."""
    basis = {'skill': skill, 'kind': kind, 'prompt': prompt}
    if options is not None:
        basis['options'] = options
    encoded = json.dumps(basis, sort_keys=True, ensure_ascii=False)
    return sha256(encoded.encode('utf-8')).hexdigest()[:16]


def suite_cases(skill, suite, frontmatter, fields):
    """Yield the material shown to the subject separately from the grading key."""
    require(isinstance(suite, dict), 'suite must be a JSON object')
    extra = sorted(set(suite) - SUITE_KEYS)
    require(not extra, f'unknown suite keys: {extra}')
    missing = sorted(SUITE_KEYS - set(suite))
    require(not missing, f'missing suite keys: {missing}')
    require(suite['skill_name'] == skill, 'wrong skill_name')

    manual_only = fields.get('disable-model-invocation', '').lower() == 'true'
    fm_sha = sha256(frontmatter.encode('utf-8')).hexdigest()[:16]

    for field, trigger in [('should_trigger', True), ('should_skip', False)]:
        texts(suite[field], 2, field)
        for prompt in suite[field]:
            if manual_only and trigger:
                require(f'${skill}' in prompt,
                        f'manual-only skill trigger must name ${skill}: {prompt}')
            yield (dict(kind='routing', prompt=prompt, frontmatter=frontmatter,
                        frontmatter_sha256=fm_sha),
                   dict(answer=trigger))

    decision = suite['decision']
    require(isinstance(decision, dict), 'decision must be an object')
    d_extra = sorted(set(decision) - DECISION_KEYS)
    require(not d_extra, f'unknown decision keys: {d_extra}')
    d_missing = sorted(DECISION_KEYS - set(decision))
    require(not d_missing, f'missing decision keys: {d_missing}')
    texts(decision['options'], 3, 'options')
    require(len(decision['options']) == 3 and decision['answer'] in ('A', 'B', 'C')
            and nonempty(decision['reason']), 'need choices A/B/C, an answer and a reason')
    yield (dict(kind='decision', prompt=decision['prompt'],
                options=dict(zip('ABC', decision['options']))),
           dict(answer=decision['answer'], reason=decision['reason']))

    tasks = suite['evals']
    require(isinstance(tasks, list) and len(tasks) >= 2, 'provide at least two work samples')
    seen = set()
    for task in tasks:
        require(isinstance(task, dict), 'task entry must be an object')
        t_extra = sorted(set(task) - TASK_ALLOWED_KEYS)
        require(not t_extra, f'unknown task keys: {t_extra}')
        t_missing = sorted(TASK_REQUIRED_KEYS - set(task))
        require(not t_missing, f'missing task keys: {t_missing}')
        number = task['id']
        require(type(number) is int and number > 0 and number not in seen, 'invalid or repeated task id')
        seen.add(number)
        texts(task['assertions'], 3, f'task {number} assertions')
        require(nonempty(task['expected_output']), f'missing expected output for task {number}')
        key = dict(expected_output=task['expected_output'], assertions=task['assertions'])
        if 'forbidden_reads' in task:
            texts(task['forbidden_reads'], 1, 'forbidden_reads')
            key['forbidden_reads'] = task['forbidden_reads']
        if 'required_reads' in task:
            texts(task['required_reads'], 1, 'required_reads')
            key['required_reads'] = task['required_reads']
        overlap = set(key.get('forbidden_reads', [])) & set(key.get('required_reads', []))
        require(not overlap, f'task {number}: forbidden_reads overlaps required_reads: {sorted(overlap)}')
        yield dict(kind='task', prompt=task['prompt']), key


def _check_openai_yaml_parity(skill_dir, manual_only):
    yaml_path = skill_dir / 'agents' / 'openai.yaml'
    if not yaml_path.is_file():
        return
    text = yaml_path.read_text(encoding='utf-8')
    has_false = bool(re.search(r'(?m)^\s*allow_implicit_invocation:\s*false\b', text))
    if manual_only:
        require(has_false,
                'disable-model-invocation: true requires policy.allow_implicit_invocation: false in agents/openai.yaml')
    else:
        require(not has_false,
                'agents/openai.yaml disables implicit invocation without disable-model-invocation: true in SKILL.md')


def _load_packages(root, bundle=None):
    index = json.loads((root / 'mask-source.json').read_text(encoding='utf-8'))
    packages = index['packages']
    suites = {p.stem: p for p in (root / 'evals').glob('*.json')}
    require(packages and packages.keys() == suites.keys(),
            f'catalog/eval mismatch: {sorted(packages.keys() ^ suites.keys())}')
    skills_dir = root / 'skills'
    if skills_dir.is_dir():
        on_disk = {p.parent.name for p in skills_dir.glob('*/SKILL.md')}
        require(on_disk == set(packages.keys()),
                f'skills/ vs mask-source.json mismatch: {sorted(on_disk ^ set(packages.keys()))}')
    if bundle is not None:
        require(bundle in index.get('bundles', {}), f'unknown bundle: {bundle}')
        bindings = index['bundles'][bundle]['skills']
        names = {binding['id'] for binding in bindings}
        require(names and len(names) == len(bindings) and names <= packages.keys()
                and all(binding['source'] == 'agentskills' for binding in bindings),
                f'expected distinct local skills in bundle: {bundle}')
        packages = {name: packages[name] for name in sorted(names)}
    return packages, suites


def catalog(root=ROOT):
    packages, suites = _load_packages(root)
    cases = {}
    for name, folder in packages.items():
        try:
            skill_dir = root / folder
            source = (skill_dir / 'SKILL.md').read_text(encoding='utf-8')
            frontmatter, fields = parse_frontmatter(source, name)
            manual_only = fields.get('disable-model-invocation', '').lower() == 'true'
            _check_openai_yaml_parity(skill_dir, manual_only)
            suite = json.loads(suites[name].read_text(encoding='utf-8'))
            prompts = set()
            for request, key in suite_cases(name, suite, frontmatter, fields):
                prompt = request['prompt']
                require(nonempty(prompt), 'empty prompt')
                normalized = ' '.join(prompt.casefold().split())
                require(normalized not in prompts, f'repeated prompt: {prompt}')
                prompts.add(normalized)
                for path in key.get('forbidden_reads', []):
                    _validate_skill_relpath(root, packages, name, path, 'forbidden_reads')
                for path in key.get('required_reads', []):
                    _validate_skill_relpath(root, packages, name, path, 'required_reads')
                request['skill'] = name
                case_id = _case_id(name, request['kind'], prompt, request.get('options'))
                require(case_id not in cases, 'case id collision')
                cases[case_id] = (dict(id=case_id, **request), dict(id=case_id, **key))
        except (ValueError, TypeError, KeyError, IndexError, OSError) as error:
            raise ValueError(f'{name}: {error}') from error
    return dict(sorted(cases.items()))


def catalog_routing_cases(root=ROOT, skill=None, bundle=None):
    """Build blind routing cases with the selected set of visible skills."""
    packages, suites = _load_packages(root, bundle)
    catalog_entries = []
    for name in sorted(packages):
        source = (root / packages[name] / 'SKILL.md').read_text(encoding='utf-8')
        frontmatter, _ = parse_frontmatter(source, name)
        catalog_entries.append({'name': name, 'frontmatter': frontmatter})

    cases = {}
    for name in sorted(packages):
        if skill and name != skill:
            continue
        suite = json.loads(suites[name].read_text(encoding='utf-8'))
        for prompt in suite['should_trigger']:
            case_id = _case_id(name, 'catalog-routing', prompt)
            require(case_id not in cases, 'catalog-routing case id collision')
            request = dict(id=case_id, kind='catalog-routing', prompt=prompt, catalog=catalog_entries)
            key = dict(id=case_id, skill=name, answer=name)
            cases[case_id] = (request, key)
    return dict(sorted(cases.items()))


def _check_markdown_links(skill_dir):
    broken = []
    for md_path in sorted(skill_dir.rglob('*.md')):
        if 'tests' in md_path.parts or 'examples' in md_path.parts:
            continue
        in_fence = False
        for lineno, line in enumerate(md_path.read_text(encoding='utf-8').splitlines(), 1):
            if FENCE_RE.match(line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            cleaned = re.sub(r'`[^`]*`', '', line)
            for match in LINK_RE.finditer(cleaned):
                target = match.group(1).strip()
                if not target or target.startswith(('#', 'http://', 'https://', 'mailto:', 'file://')):
                    continue
                target = target.split('#', 1)[0].split('?', 1)[0].strip('<>')
                if not target:
                    continue
                resolved = (md_path.parent / target).resolve()
                if not resolved.exists():
                    broken.append(f'{md_path.relative_to(skill_dir).as_posix()}:{lineno} -> {target}')
    return broken


def stats(root=ROOT, skill=None, bundle=None):
    """Report instruction/reference byte counts, eval coverage and broken local markdown links."""
    packages, suites = _load_packages(root, bundle)
    rows = []
    totals = Counter()
    all_broken = []
    for name in sorted(packages):
        if skill and name != skill:
            continue
        skill_dir = root / packages[name]
        skill_md = skill_dir / 'SKILL.md'
        source = skill_md.read_text(encoding='utf-8')
        _, fields = parse_frontmatter(source, name)
        skill_bytes = len(source.encode('utf-8'))
        desc_bytes = len(fields['description'].encode('utf-8'))
        refs_dir = skill_dir / 'references'
        ref_files = sorted(refs_dir.rglob('*.md')) if refs_dir.is_dir() else []
        ref_bytes = sum(p.stat().st_size for p in ref_files)
        suite = json.loads(suites[name].read_text(encoding='utf-8'))
        evals = suite['evals']
        with_forbid = sum(1 for t in evals if t.get('forbidden_reads'))
        with_req = sum(1 for t in evals if t.get('required_reads'))
        broken = _check_markdown_links(skill_dir)
        all_broken.extend(f'{name}/{b}' for b in broken)
        rows.append({
            'skill': name,
            'skill_md_bytes': skill_bytes,
            'description_bytes': desc_bytes,
            'references_count': len(ref_files),
            'references_bytes': ref_bytes,
            'total_md_bytes': skill_bytes + ref_bytes,
            'approx_tokens': (skill_bytes + ref_bytes + 3) // 4,
            'eval_tasks': len(evals),
            'tasks_with_forbidden_reads': with_forbid,
            'tasks_with_required_reads': with_req,
            'broken_links': broken,
        })
        totals['skill_md_bytes'] += skill_bytes
        totals['description_bytes'] += desc_bytes
        totals['references_count'] += len(ref_files)
        totals['references_bytes'] += ref_bytes
        totals['total_md_bytes'] += skill_bytes + ref_bytes
        totals['eval_tasks'] += len(evals)
        totals['tasks_with_forbidden_reads'] += with_forbid
        totals['tasks_with_required_reads'] += with_req
    totals['approx_tokens'] = (totals['total_md_bytes'] + 3) // 4
    return {
        'skills': len(rows),
        'totals': dict(totals),
        'broken_links': all_broken,
        'per_skill': rows,
    }


def _load_jsonl(path):
    rows = []
    with path.open(encoding='utf-8-sig') as file:
        for lineno, raw in enumerate(file, 1):
            stripped = raw.strip()
            if not stripped:
                continue
            try:
                row = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f'{path}:{lineno}: invalid JSON ({exc.msg})') from exc
            require(isinstance(row, dict), f'{path}:{lineno}: expected JSON object')
            rows.append(row)
    return rows


def score(cases, rows, *, known_skills=None):
    seen = set()
    failed = []
    passed = Counter()
    if known_skills is None:
        known_skills = {
            (req.get('skill') or key.get('skill', '')).casefold()
            for req, key in cases.values()
            if req.get('skill') or key.get('skill')
        }
    else:
        known_skills = {s.casefold() for s in known_skills}

    for row in rows:
        require(isinstance(row, dict) and 'id' in row and 'answer' in row,
                'each result row needs id and answer')
        case_id = row['id']
        require(case_id in cases and case_id not in seen, f'unknown or duplicate result {case_id}')
        seen.add(case_id)
        request, key = cases[case_id]
        kind = request['kind']
        skill_name = request.get('skill') or key.get('skill', '')
        answer = row['answer']
        reasons = []
        if kind == 'task':
            checks = row.get('checks')
            require(nonempty(answer) and isinstance(checks, list)
                    and len(checks) == len(key['assertions']), f'{case_id}: incomplete graded task')
            for idx, check in enumerate(checks, 1):
                require(isinstance(check, dict) and type(check.get('passed')) is bool
                        and nonempty(check.get('evidence')),
                        f'{case_id}: each check needs a boolean and evidence')
                if not check['passed']:
                    reasons.append(f'failed assertion {idx}')
            if 'forbidden_reads' in key or 'required_reads' in key:
                reads = row.get('reads')
                require(isinstance(reads, list) and len(reads) > 0 and all(map(nonempty, reads)),
                        f'{case_id}: supply a non-empty list of recorded file reads')
                for forbidden in key.get('forbidden_reads', []):
                    if any(_match_skill_file(p, forbidden, skill_name, known_skills) for p in reads):
                        reasons.append(f'forbidden read: {forbidden}')
                for required in key.get('required_reads', []):
                    if not any(_match_skill_file(p, required, skill_name, known_skills) for p in reads):
                        reasons.append(f'missing required read: {required}')
            ok = not reasons
        elif kind == 'catalog-routing':
            valid_names = {entry['name'] for entry in request.get('catalog', [])}
            require(answer is None or answer == 'none' or (isinstance(answer, str) and answer in valid_names),
                    f'{case_id}: expected a catalog skill name or null/none')
            ok = answer == key['answer']
            if not ok:
                reasons.append(f"expected {key['answer']!r}, got {answer!r}")
        else:
            require((kind == 'routing' and type(answer) is bool)
                    or (kind == 'decision' and answer in request.get('options', {})),
                    f'{case_id}: expected a boolean route or a choice letter')
            ok = answer == key['answer']
            if not ok:
                reasons.append(f"expected {key['answer']!r}, got {answer!r}")
        if ok:
            passed[kind] += 1
        else:
            failed.append(dict(skill=skill_name, kind=kind, id=case_id, reasons=reasons))
    missing = cases.keys() - seen
    require(not missing, f'missing {len(missing)} results: {sorted(missing)[:3]}')
    return dict(passed=dict(passed), failures=failed)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('check', 'export', 'key', 'score', 'stats'))
    parser.add_argument('results', nargs='?', type=Path, help='graded JSONL, for score only')
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--skill', help='a single catalog ID')
    scope.add_argument('--bundle', help='a local bundle name from mask-source.json')
    parser.add_argument('--kind', choices=EXPORT_KINDS)
    args = parser.parse_args(argv)
    if (args.action == 'score') != bool(args.results):
        parser.error('only score takes a results file')
    if args.action == 'stats' and args.kind:
        parser.error('stats does not accept --kind')
    try:
        if args.action == 'stats':
            report = stats(skill=args.skill, bundle=args.bundle)
            require(report['skills'] > 0, 'no matching skill')
            print(json.dumps(report, indent=2))
            return int(bool(report['broken_links']))

        if args.kind == 'catalog-routing':
            cases = catalog_routing_cases(skill=args.skill, bundle=args.bundle)
            all_skills = {entry['name'] for req, _ in cases.values() for entry in req['catalog']}
        else:
            all_cases = catalog()
            all_skills = {item['skill'] for item, _ in all_cases.values()}
            selected = _load_packages(ROOT, args.bundle)[0] if args.bundle is not None else all_skills
            cases = {i: (item, key) for i, (item, key) in all_cases.items()
                     if item['skill'] in selected and (not args.skill or args.skill == item['skill'])
                     and (not args.kind or args.kind == item['kind'])}
        require(cases, 'no matching skill or cases')
        if args.action in ('export', 'key'):
            for item, key in cases.values():
                print(json.dumps(item if args.action == 'export' else key, ensure_ascii=False))
        else:
            skill_ids = {item.get('skill') or key.get('skill') for item, key in cases.values()}
            summary = dict(skills=len(skill_ids),
                           cases=dict(Counter(item['kind'] for item, _ in cases.values())))
            if args.action == 'score':
                summary.update(score(cases, _load_jsonl(args.results), known_skills=all_skills))
            print(json.dumps(summary, indent=2))
            return int(bool(summary.get('failures')))
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
