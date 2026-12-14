"""clang-split: libclang-driven, behavior-preserving C++ file splitting.

Every command prints JSON on stdout. Plan-relative paths resolve against the
directory containing the plan file.
"""
import argparse
import collections
import json
import os
import sys


def _emit(obj, out=None):
    text = json.dumps(obj, indent=1, sort_keys=False)
    if out:
        with open(out, 'w', encoding='utf-8') as fh:
            fh.write(text + '\n')
        print(json.dumps({'wrote': out}))
    else:
        print(text)


def _load_plan(path):
    with open(path, encoding='utf-8') as fh:
        plan = json.load(fh)
    plan['_dir'] = os.path.dirname(os.path.abspath(path))
    return plan


def cmd_doctor(a):
    from . import cx
    lib, libdir = cx.find_libclang()
    cx.load()
    _emit({'libclang': lib, 'resource_dir': cx.resource_dir(), 'macos_sdk': cx.macos_sdk(), 'python': sys.version.split()[0]})


def cmd_analyze(a):
    from . import segments
    if a.class_line:
        g = segments.analyze_class(a.build, a.source, a.class_line)
    else:
        g = segments.analyze(a.build, a.source, a.alt_build)
    _emit(g, a.output)


def cmd_segment(a):
    from . import segments
    with open(a.graph, encoding='utf-8') as fh:
        g = json.load(fh)
    _emit(segments.segment(g, a.max_lines, a.penalty), a.output)


def cmd_plan(a):
    from . import segments
    with open(a.graph, encoding='utf-8') as fh:
        g = json.load(fh)
    with open(a.segments, encoding='utf-8') as fh:
        segs = json.load(fh)
    with open(a.names, encoding='utf-8') as fh:
        names = json.load(fh)
    if a.base:
        with open(a.base, encoding='utf-8') as fh:
            base = json.load(fh)
    else:
        base = {}
    support_max = a.ceiling - a.include_allowance if a.ceiling else None
    plan, sizes = segments.plan(g, segs, names, a.support, base, support_max=support_max,
                                support_inline=a.support_inline, detail_namespace=a.detail_namespace)
    # Private helpers land beside their users and includes add ~150 lines, so
    # a file can exceed the segment budget; report stems over the ceiling.
    over = {s: n + a.include_allowance for s, n in sizes.items() if n + a.include_allowance > a.ceiling} if a.ceiling else {}
    summary = {'lines_per_stem': sizes, 'over_ceiling': over, 'cross_tu': segments.cross_tu(g, plan)}
    if a.output:
        _emit(plan, a.output)
        print(json.dumps(summary), file=sys.stderr)
    else:
        _emit(dict(summary, plan=plan))
    if over:
        print(json.dumps({'warning': 're-segment with a smaller --max-lines', 'over_ceiling': over}), file=sys.stderr)


def cmd_extract(a):
    from . import extract, register
    plan = _load_plan(a.plan)
    reg_root = None
    if a.write and plan.get('register'):
        # Refuse a bad registration spec before any file is written.
        reg_root = register.resolve_root(plan)
        register.check(reg_root, plan['register'])
    report = extract.run(plan, write=a.write)
    if a.write and plan.get('register'):
        report['register'] = register.run(reg_root, plan['register'], write=True)
    _emit(report, a.report)


def cmd_hoist(a):
    from . import extract
    if a.base:
        with open(a.base, encoding='utf-8') as fh:
            base = json.load(fh)
    else:
        base = {}
    # Plan paths are relative to the saved plan, else to the base file, else to the working directory.
    base_dir = os.path.dirname(a.base) if a.base else os.getcwd()
    out_dir = os.path.dirname(a.output) if a.output else base_dir
    for key in ('project_root', 'closures'):
        if base.get(key):
            base[key] = os.path.relpath(os.path.join(base_dir, base[key]), out_dir)
    plan = dict(base, source=os.path.relpath(a.source, out_dir), build=os.path.relpath(a.build, out_dir))
    if a.alt_build:
        plan['alt_builds'] = [os.path.relpath(b, out_dir) for b in a.alt_build]
    base_dir = out_dir
    group = {'stem': a.stem, 'inline': True, 'entities': a.entities}
    if a.detail_namespace:
        group['detail_namespace'] = a.detail_namespace
    if a.doc:
        group['doc'] = a.doc
    plan['groups'] = [group]
    plan.pop('register', None)
    if a.output:
        os.makedirs(out_dir, exist_ok=True)
        with open(a.output, 'w', encoding='utf-8') as fh:
            fh.write(json.dumps(plan, indent=1) + '\n')
    plan['_dir'] = base_dir
    report = extract.run(plan, write=a.write)
    report['plan'] = {k: v for k, v in plan.items() if k != '_dir'}
    _emit(report)


def cmd_ipp(a):
    from . import ipp
    _emit(ipp.run(a.header, a.build, a.tu, names=a.entity, select_all=a.all, include=a.include,
                  indent=a.indent, namespace_indent=a.namespace_indent, write=a.write))


def cmd_xtu_gate(a):
    from . import xtu
    objects = xtu.objects_for(a.build, a.files) if a.build else a.files
    result = xtu.gate(objects, nm=a.nm, allow=a.allow)
    _emit(result)
    return 1 if result['count'] else 0


def cmd_prune(a):
    from . import prune
    _emit(prune.run(_load_plan(a.plan), write=a.write))


def cmd_register(a):
    from . import register
    with open(a.spec, encoding='utf-8') as fh:
        spec = json.load(fh)
    spec = spec.get('register', spec)
    _emit(register.run(a.root, spec, write=not a.dry_run))


def cmd_outline(a):
    from .cx import parse, in_file, ci
    K = ci.CursorKind
    tu, errs = parse(a.build, a.source)
    result = {'errors': [str(e) for e in errs[:5]], 'entities': []}
    if a.class_line:
        cls = next((k for k in tu.cursor.walk_preorder() if k.kind in (K.CLASS_DECL, K.STRUCT_DECL)
                    and k.is_definition() and in_file(k, a.source) and k.extent.start.line == a.class_line), None)
        if cls is None:
            raise SystemExit(f'no class definition starts on line {a.class_line}')
        stats = collections.Counter()
        lines = collections.Counter()
        for k in cls.get_children():
            kind = k.kind.name + ('_DEF' if k.kind.name in ('CXX_METHOD', 'CONSTRUCTOR', 'DESTRUCTOR', 'FUNCTION_TEMPLATE') and k.is_definition() else '')
            n = k.extent.end.line - k.extent.start.line + 1
            stats[kind] += 1
            lines[kind] += n
            result['entities'].append({'kind': kind, 'name': k.spelling, 'line': k.extent.start.line, 'lines': n})
        result['summary'] = {k: {'count': stats[k], 'lines': lines[k]} for k in stats}
        _emit(result)
        return

    def walk(c, depth, prefix):
        for k in c.get_children():
            if not in_file(k, a.source):
                continue
            s, e = k.extent.start.line, k.extent.end.line
            if k.kind == K.NAMESPACE:
                name = k.spelling or '(anonymous)'
                result['entities'].append({'kind': 'namespace', 'name': prefix + name, 'line': s, 'lines': e - s + 1})
                if depth < a.depth:
                    walk(k, depth + 1, prefix + name + '::')
            else:
                result['entities'].append({'kind': k.kind.name.lower(), 'name': prefix + k.spelling, 'line': s, 'lines': e - s + 1})
    walk(tu.cursor, 0, '')
    _emit(result)


def main(argv=None):
    p = argparse.ArgumentParser(prog='clang-split', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='command', required=True)

    s = sub.add_parser('doctor', help='show discovered libclang, resource dir and SDK')
    s.set_defaults(fn=cmd_doctor)

    s = sub.add_parser('analyze', help='entity reference graph of a source')
    s.add_argument('source')
    s.add_argument('--build', required=True, help='build directory with compile_commands.json')
    s.add_argument('--alt-build', action='append', default=[], help='second configuration whose references are merged')
    s.add_argument('--class-line', type=int, help='graph one class\'s in-class members instead')
    s.add_argument('-o', '--output')
    s.set_defaults(fn=cmd_analyze)

    s = sub.add_parser('segment', help='cohesive contiguous segments within a line budget')
    s.add_argument('graph')
    s.add_argument('--max-lines', type=int, default=1500)
    s.add_argument('--penalty', type=float, default=1.0, help='cost per segment; higher means fewer files')
    s.add_argument('-o', '--output')
    s.set_defaults(fn=cmd_segment)

    s = sub.add_parser('plan', help='extract plan from a graph, segments and segment names')
    s.add_argument('graph')
    s.add_argument('segments')
    s.add_argument('names', help='JSON mapping segment index to file stem; equal stems merge')
    s.add_argument('--support', required=True, help='stem of the header declaring shared helpers')
    s.add_argument('--base', help='plan fields to copy (source, build, namespace, register, ...)')
    s.add_argument('--ceiling', type=int, help='largest acceptable file; stems estimated above it are reported')
    s.add_argument('--include-allowance', type=int, default=150, help='lines added to each estimate for includes')
    s.add_argument('--support-inline', action='store_true',
                   help='write support groups header-only: whole inline definitions, no .cpp (no new cross-TU calls)')
    s.add_argument('--detail-namespace', help='namespace for inline support helpers (default <stem_snake>_detail)')
    s.add_argument('-o', '--output')
    s.set_defaults(fn=cmd_plan)

    s = sub.add_parser('extract', help='move planned entities into new files')
    s.add_argument('plan')
    s.add_argument('--write', action='store_true', help='write files; default is a dry run')
    s.add_argument('--report')
    s.set_defaults(fn=cmd_extract)

    s = sub.add_parser('prune-includes', help='drop includes the source no longer uses')
    s.add_argument('plan')
    s.add_argument('--write', action='store_true')
    s.set_defaults(fn=cmd_prune)

    s = sub.add_parser('register', help='run the registration hook alone')
    s.add_argument('root')
    s.add_argument('spec', help='register spec, or a plan containing "register"')
    s.add_argument('--dry-run', action='store_true')
    s.set_defaults(fn=cmd_register)

    s = sub.add_parser('hoist-helpers', help='move named entities into a private header-only inline header')
    s.add_argument('source')
    s.add_argument('entities', nargs='+', help='entity keys from analyze')
    s.add_argument('--build', required=True)
    s.add_argument('--alt-build', action='append', default=[])
    s.add_argument('--stem', required=True, help='stem of the private header')
    s.add_argument('--detail-namespace', help='replaces the anonymous namespace (default <stem_snake>_detail)')
    s.add_argument('--doc', help='comment placed before the header\'s namespace')
    s.add_argument('--base', help='plan fields to copy (namespace, indent, guard_prefix, ...); paths stay relative to it')
    s.add_argument('--write', action='store_true', help='write files; default is a dry run')
    s.add_argument('-o', '--output', help='also save the generated plan')
    s.set_defaults(fn=cmd_hoist)

    s = sub.add_parser('ipp', help='move a header\'s function bodies into <Header>.ipp as inline definitions')
    s.add_argument('header')
    s.add_argument('--build', required=True)
    s.add_argument('--tu', help='source whose compile command parses the header (default: same stem in the build)')
    s.add_argument('--entity', action='append', help='candidate key to move (repeatable); default lists candidates')
    s.add_argument('--all', action='store_true', help='move every eligible candidate')
    s.add_argument('--include', help='spelling of the .ipp include, e.g. "<lib/Header.ipp>" (default: quoted basename)')
    s.add_argument('--indent', default='\t', help='one indentation level (default tab); a number means spaces')
    s.add_argument('--namespace-indent', type=int, default=1)
    s.add_argument('--write', action='store_true')
    s.set_defaults(fn=cmd_ipp)

    s = sub.add_parser('xtu-gate', help='fail when split siblings call each other\'s non-inline functions')
    s.add_argument('files', nargs='+', help='objects compiled from files that were one TU before the split '
                                            '(sources with --build)')
    s.add_argument('--build', help='map source files to their objects through compile_commands.json')
    s.add_argument('--nm', default=os.environ.get('NM', 'nm'))
    s.add_argument('--allow', action='append', default=[], help='regex of demangled symbols to accept')
    s.set_defaults(fn=cmd_xtu_gate)

    s = sub.add_parser('outline', help='top-level entities with line spans, or one class\'s members')
    s.add_argument('source')
    s.add_argument('--build', required=True)
    s.add_argument('--depth', type=int, default=2)
    s.add_argument('--class-line', type=int)
    s.set_defaults(fn=cmd_outline)

    a = p.parse_args(argv)
    for attr in ('source', 'build'):
        if getattr(a, attr, None):
            setattr(a, attr, os.path.abspath(getattr(a, attr)))
    a.alt_build = [os.path.abspath(b) for b in getattr(a, 'alt_build', [])]
    for attr in ('output', 'report', 'graph', 'segments', 'names', 'base', 'plan', 'spec', 'header', 'tu'):
        if getattr(a, attr, None):
            setattr(a, attr, os.path.abspath(getattr(a, attr)))
    from .cx import SetupError
    try:
        return a.fn(a) or 0
    except SetupError as exc:
        print(json.dumps({'error': str(exc)}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
