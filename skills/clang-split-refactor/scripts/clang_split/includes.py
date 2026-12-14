"""Include-what-you-use from a translation unit's own direct includes.

Each direct include directive of the source is parsed alone (same flags) to get
the files it brings in. An entity needs, for each file declaring something it
references, the direct include with the smallest closure containing that file.
"""
import json, os, re, sys, hashlib
from .cx import ci, parse_args_for, real

INCLUDE_RE = re.compile(rb'^[ \t]*#[ \t]*include[ \t]*([<"][^>"]+[>"])', re.M)


def direct_includes(data):
    return [m.group(1).decode() for m in INCLUDE_RE.finditer(data)]


STD = 'algorithm any array atomic barrier bit charconv chrono cmath compare concepts condition_variable cstddef cstdint cstdlib cstring cerrno deque exception expected filesystem format fstream functional future initializer_list iomanip iostream istream iterator latch limits list map memory mutex new numeric optional ostream queue ranges ratio semaphore set shared_mutex source_location span sstream stdexcept stop_token string string_view system_error thread tuple type_traits typeindex typeinfo unordered_map unordered_set utility variant vector'.split()


def _probe_missing(build, source, cache_path, cache, targets):
    missing = [inc for inc in targets if inc not in cache]
    if not missing:
        return cache
    os.makedirs(os.path.dirname(os.path.abspath(cache_path)), exist_ok=True)
    args, directory = parse_args_for(build, source)
    os.chdir(directory)
    index = ci.Index.create()
    src_dir = os.path.dirname(source)
    for inc in missing:
        # The probe sits beside the source so quoted includes resolve the same way.
        probe = os.path.join(src_dir, '.clang_split_probe_' + hashlib.sha1(inc.encode()).hexdigest()[:10] + '.cpp')
        with open(probe, 'w', encoding='utf-8') as fh:
            fh.write(f'#include {inc}\n')
        try:
            tu = index.parse(probe, args=args)
            files = sorted({real(i.include.name) for i in tu.get_includes()})
        finally:
            os.remove(probe)
        cache[inc] = files
    with open(cache_path, 'w', encoding='utf-8') as fh:
        json.dump(cache, fh)
    return cache


def closure_index(build, source, cache_path, probe_std=False):
    if os.path.exists(cache_path):
        with open(cache_path, encoding='utf-8') as fh:
            cache = json.load(fh)
    else:
        cache = {}
    with open(source, 'rb') as fh:
        data = fh.read()
    targets = list(dict.fromkeys(direct_includes(data) + ([f'<{h}>' for h in STD] if probe_std else [])))
    return _probe_missing(build, source, cache_path, cache, targets)


def probe_std_closures(build, source, cache_path, cache):
    """Lazily probe standard library header closures when a system-header macro needs matching."""
    return _probe_missing(build, source, cache_path, cache, [f'<{h}>' for h in STD])


def needed_includes(cursors, src, cache, extra_files=()):
    files = set(extra_files)
    for c in cursors:
        for k in c.walk_preorder():
            r = k.referenced
            if r is None or r.location.file is None:
                continue
            files.add(real(r.location.file.name))
    files.discard(real(src))
    sized = sorted(((inc, frozenset(closure)) for inc, closure in cache.items()), key=lambda kv: len(kv[1]))
    chosen = []
    unresolved = []
    for f in sorted(files):
        for inc, closure in sized:
            if f in closure:
                if inc not in chosen:
                    chosen.append(inc)
                break
        else:
            unresolved.append(f)
    return chosen, unresolved
