"""Zero-overhead gate: calls a split turned into calls between translation units.

Without link-time optimization a call can be inlined only when the callee's
definition is in the caller's translation unit. Given the objects compiled from
files that were one translation unit before a split, every symbol one object
leaves undefined and a sibling defines as a global function (nm types T/W) is
a call that crossed a new file boundary.
"""
import os
import re
import shutil
import subprocess

from .cx import SetupError, compile_entry, _entry_args

DEFINED = frozenset('TW')


def symbols(obj, nm='nm'):
    """(defined global functions, undefined symbols) of one object, from POSIX nm output."""
    if not os.path.isfile(obj):
        raise SetupError(f'xtu-gate: object {obj} not found; build first (Debug, no LTO)')
    try:
        out = subprocess.run([nm, '-P', '-g', obj], capture_output=True, text=True)
    except OSError as exc:
        raise SetupError(f'xtu-gate: cannot run {nm}: {exc}; set --nm or NM') from exc
    if out.returncode:
        raise SetupError(f'xtu-gate: {nm} failed on {obj}: {out.stderr.strip()}')
    defined, undefined = set(), set()
    for line in out.stdout.splitlines():
        parts = line.split()
        if len(parts) < 2 or line.rstrip().endswith(':'):
            continue  # archive member headers
        name, kind = parts[0], parts[1]
        if kind == 'U':
            undefined.add(name)
        elif kind in DEFINED:
            defined.add(name)
    return defined, undefined


def demangle(names):
    tool = shutil.which('c++filt') or shutil.which('llvm-cxxfilt')
    if not tool or not names:
        return {n: n for n in names}
    out = subprocess.run([tool], input='\n'.join(names) + '\n', capture_output=True, text=True)
    lines = out.stdout.split('\n')
    if out.returncode or len(lines) < len(names):
        return {n: n for n in names}
    return dict(zip(names, lines))


def objects_for(build, sources):
    """Object file of each source, from the `-o` flag of its compile command."""
    objs = []
    for src in sources:
        e = compile_entry(build, os.path.abspath(src))
        args = _entry_args(e)
        out = next((args[i + 1] for i, x in enumerate(args) if x == '-o' and i + 1 < len(args)), None)
        out = out or next((x[2:] for x in args if x.startswith('-o') and len(x) > 2), None)
        out = out or e.get('output')
        if not out:
            raise SetupError(f'xtu-gate: no -o for {src} in {build}/compile_commands.json')
        objs.append(os.path.normpath(os.path.join(e['directory'], out)))
    return objs


def gate(objects, nm='nm', allow=()):
    tables = {o: symbols(o, nm) for o in objects}
    order = {o: i for i, o in enumerate(tables)}
    defined_by = {}
    for p, (defined, _) in tables.items():
        for s in defined:
            defined_by.setdefault(s, []).append(p)
    found = []
    for o, (_, undefined) in tables.items():
        hits = []
        for s in undefined:
            for p in defined_by.get(s, ()):
                if p != o:
                    hits.append((order[p], p, s))
        hits.sort()
        found.extend((o, p, s) for _, p, s in hits)
    names = demangle(sorted({s for _, _, s in found}))
    allowed = [re.compile(x) for x in allow]
    cross, accepted = [], 0
    for o, p, s in found:
        text = names.get(s, s)
        if any(x.search(text) for x in allowed):
            accepted += 1
            continue
        cross.append({'object': os.path.relpath(o), 'defined_in': os.path.relpath(p), 'symbol': s, 'demangled': text})
    return {'objects': [os.path.relpath(o) for o in objects], 'cross_tu': cross, 'count': len(cross), 'allowed': accepted}
