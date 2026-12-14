"""Registration hooks: tell the build about files a split created.

The default hook inserts generated files after an anchor line in CMake (or any
line-oriented) lists. Projects with manifests, digests or pins supply their own
command through `register.command` in the plan; it runs from the registration
root with CLANG_SPLIT_FILES set to the new files (newline separated,
root-relative).

`dir` and every `lists[].file` are relative to the registration root:
`register.root` (relative to the plan file), else the plan's `project_root`,
else the git root of `source`.
"""
import os
import re
import subprocess
from pathlib import Path

from .cx import SetupError, git_root

ROOT_ORDER = 'register.root, else project_root, else the git root of source'


def resolve_root(plan):
    """Registration root for a loaded plan (see the module docstring)."""
    base = plan.get('_dir', os.getcwd())
    spec = plan.get('register') or {}
    if spec.get('root'):
        return os.path.realpath(os.path.join(base, spec['root']))
    if plan.get('project_root'):
        return os.path.realpath(os.path.join(base, plan['project_root']))
    return git_root(os.path.join(base, plan['source']))


def check(root, spec):
    """Refuse a spec whose lists or unique anchors are missing, before any file is written."""
    for lst in spec.get('lists', []):
        path = os.path.join(root, lst['file'])
        if not os.path.isfile(path):
            raise SetupError(f'register: list {lst["file"]!r} not found at {path}; '
                             f'lists[].file and dir resolve against {ROOT_ORDER} (root used: {root})')
        lines = Path(path).read_text(encoding='utf-8').split('\n')
        hits = sum(1 for ln in lines if ln.strip() == lst['anchor'])
        if hits != 1:
            raise SystemExit(f'{lst["file"]}: anchor {lst["anchor"]!r} found {hits} times, expected 1')


def generated_files(directory, prefix, extensions=('.cpp', '.hpp', '.h', '.cc', '.cxx', '.hh', '.ipp')):
    if not os.path.isdir(directory):
        return []
    return sorted(f for f in os.listdir(directory) if f.startswith(prefix) and f.endswith(tuple(extensions)))


def _generated(root, spec):
    directory = os.path.join(root, spec['dir'])
    if not os.path.isdir(directory):
        raise SetupError(f'register: dir {spec["dir"]!r} not found at {directory}; '
                         f'it resolves against {ROOT_ORDER} (root used: {root})')
    return generated_files(directory, spec['prefix'])


def insert_after_anchor(root, spec, write=True):
    """spec: {"dir", "prefix", "lists": [{"file", "anchor", "entry", "kinds"}]}.

    Each list must contain its anchor exactly once. Earlier generated entries that
    directly follow the anchor are replaced, so re-running is idempotent.
    """
    check(root, spec)
    names = _generated(root, spec)
    changed = []
    for lst in spec['lists']:
        path = os.path.join(root, lst['file'])
        lines = Path(path).read_text(encoding='utf-8').split('\n')
        kinds = tuple(lst.get('kinds', ['.cpp']))
        entries = [lst['entry'].format(name=n) for n in names if n.endswith(kinds)]
        prior = re.compile(re.escape(lst['entry']).replace(re.escape('{name}'), re.escape(spec['prefix']) + r'\S+'))
        out, hits, i = [], 0, 0
        while i < len(lines):
            ln = lines[i]
            out.append(ln)
            i += 1
            if ln.strip() == lst['anchor']:
                hits += 1
                indent = re.match(r'^\s*', ln).group(0)
                while i < len(lines) and prior.fullmatch(lines[i].strip()):
                    i += 1
                out += [indent + e for e in entries]
        if hits != 1:
            raise SystemExit(f'{lst["file"]}: anchor {lst["anchor"]!r} found {hits} times, expected 1')
        if write:
            Path(path).write_text('\n'.join(out), encoding='utf-8')
        changed.append(lst['file'])
    return {'root': root, 'files': names, 'lists': changed}


def run(root, spec, write=True):
    if spec.get('command'):
        names = _generated(root, spec)
        env = dict(os.environ, CLANG_SPLIT_FILES='\n'.join(os.path.join(spec['dir'], n) for n in names))
        if not write:
            return {'root': root, 'files': names, 'command': spec['command'], 'ran': False}
        res = subprocess.run(spec['command'], shell=isinstance(spec['command'], str), cwd=root, env=env)
        if res.returncode:
            raise SystemExit(f'registration command failed with {res.returncode}')
        return {'root': root, 'files': names, 'command': spec['command'], 'ran': True}
    return insert_after_anchor(root, spec, write)
