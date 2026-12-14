"""Drop a source's include directives that nothing it still contains uses.

Kept: the source's own header, includes chosen for declarations referenced in
any configured build (matched by spelling or by the file the directive opens),
headers defining macros the source tests in directives, includes under a
platform guard (their branch was not parsed), and the plan's `keep_includes`.
"""
import glob as _glob
import os
import re
import subprocess

from .cx import parse, parse_args_for, include_dirs, git_root, is_system, ci, real
from .includes import closure_index
from .stdmap import std_header, qt_header
from .extract import DIRECTIVE, HEADER_GLOBS, PLATFORM_MACROS, implied_refs

INCLUDE = re.compile(r'^\s*#\s*include\s*([<"][^>"]+[>"])')
HEADER_EXTS = ('.h', '.hh', '.hpp', '.hxx', '.h++', '.ipp', '.inl')


def own_header(inc, src, first=False):
    """True when `inc` names the header `src` implements.

    Same stem (`<a/b/Flow.hpp>` for `Flow.cpp`), or, for the file's first
    include, a stem the source's stem extends (`Flow.hpp` for `FlowPolicy.cpp`
    or `flow_policy.cpp`), the associated-header convention of clang-format.
    """
    stem, ext = os.path.splitext(os.path.basename(inc[1:-1]))
    if ext.lower() not in HEADER_EXTS:
        return False
    sstem = os.path.splitext(os.path.basename(src))[0]
    if stem == sstem:
        return True
    if first and stem and sstem.startswith(stem):
        rest = sstem[len(stem):]
        return rest[0] in '_-.' or rest[0].isupper()
    return False


def run(plan, write=False):
    K = ci.CursorKind
    base_dir = plan.get('_dir', os.getcwd())
    src = os.path.realpath(os.path.join(base_dir, plan['source']))
    build = os.path.join(base_dir, plan['build'])
    builds = [build] + [os.path.join(base_dir, b) for b in plan.get('alt_builds', [])]
    closures = os.path.join(base_dir, plan.get('closures', os.path.join(build, 'clang_split_closures.json')))
    root = os.path.realpath(os.path.join(base_dir, plan['project_root']) if plan.get('project_root') else git_root(src))
    keep = set(plan.get('keep_includes', []))
    platform_guards = PLATFORM_MACROS | set(plan.get('platform_macros', []))
    with open(src, encoding='utf-8') as fh:
        text = fh.read()
    lines = text.split('\n')
    cache = closure_index(build, src, closures)
    sized = sorted(((inc, frozenset(closure)) for inc, closure in cache.items()), key=lambda kv: len(kv[1]))
    pargs, _ = parse_args_for(build, src)
    idirs = [real(d) for d in include_dirs(pargs)]
    qt_dirs = []
    for i, a in enumerate(pargs):
        if a == '-iframework' and i + 1 < len(pargs):
            qt_dirs += _glob.glob(os.path.join(pargs[i + 1], 'Qt*.framework', 'Headers'))
    for d in idirs:
        for m in ('QtCore', 'QtGui', 'QtWidgets', 'QtNetwork'):
            for cand in (os.path.join(d, m), os.path.join(d, m + '.framework', 'Headers')):
                if os.path.isdir(cand):
                    qt_dirs.append(cand)
        base_d = os.path.basename(d.rstrip('/'))
        if base_d == 'Headers' or base_d.startswith('Qt'):
            qt_dirs.append(d)

    src_dir = os.path.dirname(src)

    def project_include(f):
        if not f.startswith(root + os.sep) or is_system(f):
            return None
        if os.path.dirname(f) == src_dir:
            return f'"{os.path.basename(f)}"'
        best = min((f[len(d) + 1:] for d in idirs if f.startswith(d + os.sep)), key=len, default=None)
        return f'"{best}"' if best else None

    needed_files, needed = set(), set()
    opened = {}  # line of a direct include -> file it opens, in any build
    for b in builds:
        tu, errs = parse(b, src, detailed=True)
        if errs:
            raise SystemExit(f'parse errors in {b}: {[str(e) for e in errs[:2]]}')
        for inc_ in tu.get_includes():
            if inc_.depth == 1 and inc_.source is not None and real(inc_.source.name) == src:
                opened.setdefault(inc_.location.line, set()).add(real(inc_.include.name))
        src_cursors = []
        for c in tu.cursor.walk_preorder():
            if c.location.file is None or real(c.location.file.name) != src:
                continue
            src_cursors.append(c)
            if c.is_definition() and c.canonical is not None and c.canonical.location.file is not None:
                # A definition keeps the header that declares it.
                cf = real(c.canonical.location.file.name)
                if cf != src and not is_system(cf):
                    needed_files.add(cf)
            if c.kind == K.MACRO_INSTANTIATION and c.referenced is not None and c.referenced.location.file is not None:
                mf = real(c.referenced.location.file.name)
                if mf != src and not is_system(mf):
                    needed_files.add(mf)
        for _, r in implied_refs(src_cursors):
            if r is None or r.location.file is None or r.kind in (K.NAMESPACE, K.NAMESPACE_ALIAS):
                continue
            rd = r.get_definition()
            if rd is not None and rd.location.file is not None:
                r = rd
            f = real(r.location.file.name)
            if f == src:
                continue
            canon = std_header(r) or qt_header(r, qt_dirs)
            if canon:
                needed.add(canon)
            elif not is_system(f):
                needed_files.add(f)
    for f in needed_files:
        rel = project_include(f)
        if rel:
            needed.add(rel)
            continue
        for inc, closure in sized:
            if f in closure:
                needed.add(inc)
                break
    tested = set()
    for ln in lines:
        m = DIRECTIVE.match(ln.encode())
        if m and m.group(1) != b'endif':
            tested |= set(re.findall(r'[A-Za-z_]\w*', m.group(2).decode())) - {'defined'}
    if tested:
        out = subprocess.run(['git', '-C', root, 'grep', '-l', '-E',
                              r'^\s*#\s*define\s+(' + '|'.join(sorted(tested)) + r')\b', '--'] + HEADER_GLOBS,
                             capture_output=True, text=True).stdout
        for path in out.splitlines():
            rel = project_include(os.path.realpath(os.path.join(root, path)))
            if rel:
                needed.add(rel)
    needed_names = {n[1:-1] for n in needed}
    kept_lines, dropped, stack = [], [], []
    first_include = True
    for line_no, ln in enumerate(lines, start=1):
        d = re.match(r'^\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)', ln)
        if d:
            if d.group(1) in ('if', 'ifdef', 'ifndef'):
                stack.append(d.group(2))
            elif d.group(1) == 'endif' and stack:
                stack.pop()
            kept_lines.append(ln)
            continue
        m = INCLUDE.match(ln)
        if m:
            inc = m.group(1)
            guarded = any(set(re.findall(r'[A-Za-z_]\w*', s)) & platform_guards for s in stack)
            own = own_header(inc, src, first_include)
            first_include = False
            # Spelling may differ (`<a/b.hpp>` versus a generated `"a/b.hpp"`),
            # so compare names and the file the directive opens as well.
            used = inc[1:-1] in needed_names or bool(opened.get(line_no, set()) & needed_files)
            if own or used or inc in keep or guarded:
                kept_lines.append(ln)
            else:
                dropped.append(inc)
            continue
        kept_lines.append(ln)
    result = '\n'.join(kept_lines)
    empty = re.compile(r'\n[ \t]*#[ \t]*if[^\n]*\n(?:[ \t]*\n)*[ \t]*#[ \t]*endif[^\n]*(?=\n)')
    while True:
        t2 = empty.sub('', result)
        if t2 == result:
            break
        result = t2
    result = re.sub(r'\n{3,}', '\n\n', result)
    if write:
        with open(src, 'w', encoding='utf-8') as fh:
            fh.write(result)
    return {'dropped': dropped, 'kept': sum(1 for ln in kept_lines if INCLUDE.match(ln)), 'written': bool(write)}
