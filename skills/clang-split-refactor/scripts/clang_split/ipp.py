"""Move function bodies out of a header into `<Header>.ipp`, included at its end.

The definitions stay inline and visible to every includer, so the header gets
shorter without turning any call into a call between translation units.
Candidates: in-class member function definitions, free function definitions
and out-of-line member definitions at namespace scope. Templates, `constexpr`
/ `consteval` functions and deduced return types stay in the header: callers
need them before the end of the header.

The header is parsed through a source that includes it (`--tu`), with that
source's compile command.
"""
import json
import os
import re

from . import outliner
from .cx import SetupError, in_file, kinds, parse
from .extract import (condition_frames, enclosing_namespace, function_parts_free, inline_edit, leading_comment_start,
                      line_start, ns_wrap, reindent, span_end_offset)
from .outliner import RECORDS, body_of, dedent, function_parts, indent_of, is_outlinable, toks

K = kinds
METHODS = ('CXX_METHOD', 'CONSTRUCTOR', 'DESTRUCTOR', 'CONVERSION_FUNCTION')


def default_tu(build, header):
    """A source in the build with the header's stem (Flow.hpp -> Flow.cpp)."""
    path = os.path.join(build, 'compile_commands.json')
    if not os.path.isfile(path):
        raise SetupError(f'{path} missing: configure with -DCMAKE_EXPORT_COMPILE_COMMANDS=ON')
    stem = os.path.splitext(os.path.basename(header))[0]
    for e in json.load(open(path)):
        f = os.path.realpath(os.path.join(e['directory'], e['file']))
        if os.path.splitext(os.path.basename(f))[0] == stem:
            return f
    raise SetupError(f'no source named {stem}.* in {path}; pass --tu with a source that includes {header}')


def include_guard(lines):
    """Guard macro and the index of its closing #endif, or (None, None)."""
    code = [i for i, ln in enumerate(lines) if ln.strip() and not ln.strip().startswith(b'//')]
    if len(code) < 2:
        return None, None
    m = re.match(rb'\s*#\s*ifndef\s+(\w+)', lines[code[0]])
    d = re.match(rb'\s*#\s*define\s+(\w+)', lines[code[1]])
    if not (m and d and m.group(1) == d.group(1)):
        return None, None
    last = code[-1]
    if not re.match(rb'\s*#\s*endif\b', lines[last]):
        return None, None
    return m.group(1).decode(), last


def _words(tu, c):
    return [t.spelling for t in toks(tu, c.extent.start, c.location) if t.extent.start.offset < c.location.offset]


def _ineligible(tu, c):
    words = _words(tu, c)
    if 'constexpr' in words or 'consteval' in words:
        return 'constexpr functions stay in the header for constant evaluation'
    body = body_of(c)
    after = [t.spelling for t in toks(tu, c.location, body.extent.start)] if body is not None else []
    lead = [w for w in words if w not in ('[', ']', 'nodiscard', 'maybe_unused', ',', 'static', 'inline', 'virtual', 'explicit')]
    if lead[:1] == ['auto'] and '->' not in after:
        return 'deduced return types stay in the header'
    return None


def candidates(tu, header):
    """(key, kind, cursor, qualifier, reason-or-None) for every function body in the header."""
    found = []

    def members(rec, qual):
        for m in rec.get_children():
            if not in_file(m, header):
                continue
            if m.kind in RECORDS and m.is_definition():
                members(m, f'{qual}::{m.spelling}')
            elif m.kind == K.FUNCTION_TEMPLATE and m.is_definition():
                found.append((f'{qual}::{m.spelling}', 'member', m, qual, 'templates stay in the header'))
            elif is_outlinable(m):
                found.append((f'{qual}::{m.spelling}', 'member', m, qual, _ineligible(tu, m)))

    def visit(c):
        for k in c.get_children():
            if not in_file(k, header):
                continue
            if k.kind == K.NAMESPACE:
                visit(k)
            elif k.kind in RECORDS and k.is_definition():
                members(k, k.spelling)
            elif k.kind == K.FUNCTION_TEMPLATE and k.is_definition():
                found.append((k.spelling, 'free', k, '', 'templates stay in the header'))
            elif k.kind == K.FUNCTION_DECL and k.is_definition():
                found.append((k.spelling, 'free', k, '', _ineligible(tu, k)))
            elif k.kind.name in METHODS and k.is_definition():
                qual, p = [], k.semantic_parent
                while p is not None and p.kind in RECORDS:
                    qual.insert(0, p.spelling)
                    p = p.semantic_parent
                q = '::'.join(qual)
                found.append((f'{q}::{k.spelling}', 'outline', k, q, _ineligible(tu, k)))

    visit(tu.cursor)
    seen, out = set(), []
    for key, kind, c, qual, why in found:
        if key in seen:
            key = f'{key}@{c.extent.start.line}'
        seen.add(key)
        out.append((key, kind, c, qual, why))
    return out


def run(header, build, tu_src=None, names=None, select_all=False, include=None, indent='\t', namespace_indent=1,
        write=False):
    header = os.path.realpath(header)
    unit = ' ' * int(indent) if str(indent).isdigit() else indent
    outliner.UNIT = unit.encode()
    NS = int(namespace_indent)
    tu_src = os.path.realpath(tu_src) if tu_src else default_tu(build, header)
    tu, errs = parse(build, tu_src)
    if errs:
        raise SystemExit(f'parse errors: {[str(e) for e in errs[:3]]}')
    data = open(header, 'rb').read()
    lines = data.split(b'\n')
    frames = condition_frames(lines)
    guard, guard_end = include_guard(lines)
    guard_frame = f'#if !defined({guard})' if guard else None
    compact = re.search(rb'^\s*namespace\s+\w+(::\w+)+\s*\{', data, re.M) is not None
    cands = candidates(tu, header)
    report = {'header': header, 'tu': tu_src,
              'candidates': [{'key': k, 'kind': kind, 'line': c.extent.start.line, **({'stays': why} if why else {})}
                             for k, kind, c, _, why in cands],
              'notes': [], 'moved': [], 'written': False}
    by_key = {k: (kind, c, q, why) for k, kind, c, q, why in cands}
    if select_all:
        chosen = [k for k, _, _, _, why in cands if not why]
    else:
        chosen = list(names or [])
    for k in chosen:
        if k not in by_key:
            raise SystemExit(f'unknown candidate {k}; run without --entity to list them')
        if by_key[k][3]:
            raise SystemExit(f'{k}: {by_key[k][3]}')
    stem, _ = os.path.splitext(header)
    ipp_path = stem + '.ipp'
    spelling = include or f'"{os.path.basename(ipp_path)}"'
    report['ipp'] = ipp_path
    report['include'] = spelling
    if not chosen:
        return report

    edits, blocks = [], []
    for k in sorted(chosen, key=lambda k: by_key[k][1].extent.start.offset):
        kind, c, qual, _ = by_key[k]
        fr = tuple(f for f in (frames[c.extent.start.line] or ()) if f != guard_frame)
        ns = enclosing_namespace(c)
        path = ([ns] if compact else ns.split('::')) if ns else []
        target = NS * len(path)
        start = c.extent.start.offset
        cur = indent_of(data, start)
        if kind == 'member':
            decl, definition, lead = function_parts(tu, c, data, qual)
            if lead:
                report['notes'].append(f'{k}: leading return type "{lead}" may need {qual}:: in {os.path.basename(ipp_path)}')
            edits.append((start, c.extent.end.offset, decl))
            text = unit.encode() * target + b'inline ' + dedent(definition, cur - target)
        elif kind == 'free':
            decl, definition, _ = function_parts_free(tu, c, data)
            edits.append((start, c.extent.end.offset, inline_edit(tu, c, start, decl)))
            if b'static' not in decl.split(b'(')[0].split() and b'inline' not in decl.split(b'(')[0].split():
                m = re.match(rb'(template\s*<\s*>\s*)?', definition)
                definition = definition[:m.end()] + b'inline ' + definition[m.end():]
            text = unit.encode() * target + dedent(definition, cur - target)
        else:
            sline = leading_comment_start(lines, c.extent.start.line)
            soff = sum(len(ln) + 1 for ln in lines[:sline - 1])
            eoff = span_end_offset(data, c)
            ls = line_start(data, start)
            edits.append((soff, eoff, b''))
            text = reindent(data[soff:ls] + inline_edit(tu, c, ls, data[ls:eoff]), cur, target)
        blocks.append((tuple(path), fr, text.decode().rstrip('\n')))
        report['moved'].append(k)

    out, pos = bytearray(), 0
    for a, b, r in sorted(edits):
        out += data[pos:a] + r
        pos = b
        if not r:  # a removed span takes its line break and one blank line
            for _ in range(2):
                if data[pos:pos + 1] == b'\n':
                    pos += 1
    out += data[pos:]
    text = bytes(out)
    inc_line = f'#include {spelling}'.encode()
    if inc_line not in text:
        hl = text.split(b'\n')
        g2, end2 = include_guard(hl)
        if g2:
            hl[end2:end2] = [inc_line, b'']
        else:
            while hl and not hl[-1].strip():
                hl.pop()
            hl += [b'', inc_line, b'']
        text = b'\n'.join(hl)
    body = ns_wrap(blocks, unit, 0, NS)
    if os.path.exists(ipp_path):
        old = open(ipp_path, encoding='utf-8').read().rstrip('\n').split('\n')
        close = [old.pop()] if guard and old and old[-1].startswith('#endif') else []
        ipp = '\n'.join(old + ['', body, ''] + close + ([''] if close else []))
    else:
        name = os.path.basename(header)
        if guard:
            g = re.sub(r'(_HPP|_HXX|_HH|_H)$', '', guard) + '_IPP'
            head, tail = [f'#ifndef {g}', f'#define {g}', ''], ['', '#endif', '']
        else:
            head, tail = ['#pragma once', ''], ['']
        ipp = '\n'.join(head + [f'// Inline definitions for {name}; included at the end of that header.', '', body] + tail)
    report['header_lines'] = len(text.split(b'\n'))
    report['ipp_lines'] = len(ipp.split('\n'))
    if write:
        open(header, 'wb').write(text)
        open(ipp_path, 'w', encoding='utf-8').write(ipp)
        report['written'] = True
    return report
