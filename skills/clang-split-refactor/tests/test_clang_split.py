"""Self-tests for clang-split against the bundled corpus; no external project needed.

Pure-Python tests always run. Corpus tests need libclang, CMake, a C++20
compiler and git, and skip with the reason when one is missing.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / 'scripts'
CORPUS = HERE / 'corpus'
sys.path.insert(0, str(SCRIPTS))

from clang_split import register, segments, xtu  # noqa: E402
from clang_split.extract import condition_frames, frames_at, ns_wrap, snake, unmark, wrap  # noqa: E402
from clang_split.prune import own_header  # noqa: E402


def _toolchain_problem():
    for tool in ('cmake', 'git'):
        if shutil.which(tool) is None:
            return f'{tool} not on PATH'
    try:
        from clang_split import cx
        cx.load()
    except Exception as exc:  # SetupError or a broken binding
        return f'libclang unavailable: {exc}'
    return None


def _run(cmd, cwd, check=True):
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and res.returncode:
        raise AssertionError(f'{cmd} failed ({res.returncode}):\n{res.stdout}\n{res.stderr}')
    return res


def _cli(args, cwd, expect=0):
    env = dict(os.environ, PYTHONPATH=str(SCRIPTS), PYTHONDONTWRITEBYTECODE='1')
    res = subprocess.run([sys.executable, '-B', '-m', 'clang_split'] + args, cwd=cwd, env=env, capture_output=True, text=True)
    if res.returncode != expect:
        raise AssertionError(f'clang-split {args} exited {res.returncode}, expected {expect}:\n{res.stdout}\n{res.stderr}')
    return json.loads(res.stdout)


def _object_toolchain_problem():
    for tool in ('c++', 'nm'):
        if shutil.which(tool) is None:
            return f'{tool} not on PATH'
    return None


class PurePythonTests(unittest.TestCase):
    def test_condition_frames_cover_if_elif_else(self):
        lines = [b'#if A', b'a', b'#elif B', b'b', b'#else', b'c', b'#endif', b'd']
        frames = condition_frames(lines)
        self.assertEqual(frames[2], ('#if A',))
        self.assertEqual(frames[4], ('#if !(A) && (B)',))
        self.assertEqual(frames[6], ('#if !(A) && !(B)',))
        self.assertEqual(frames[8], ())

    def test_ifdef_else_becomes_negated_defined(self):
        frames = condition_frames([b'#ifdef X', b'x', b'#else', b'y', b'#endif'])
        self.assertEqual(frames[2], ('#if defined(X)',))
        self.assertEqual(frames[4], ('#if !defined(X)',))

    def test_wrap_merges_adjacent_frames(self):
        text = wrap([(('#if A',), 'one'), (('#if A',), 'two'), ((), 'three')])
        self.assertEqual(text.count('#if A'), 1)
        self.assertTrue(text.endswith('three'))

    def test_segment_respects_budget_and_keeps_callers_together(self):
        g = {
            'a': {'line': 1, 'end': 10, 'helper': False, 'kind': 'CXX_METHOD', 'refs': ['b']},
            'b': {'line': 11, 'end': 20, 'helper': False, 'kind': 'CXX_METHOD', 'refs': ['a']},
            'c': {'line': 21, 'end': 30, 'helper': False, 'kind': 'CXX_METHOD', 'refs': ['d']},
            'd': {'line': 31, 'end': 40, 'helper': False, 'kind': 'CXX_METHOD', 'refs': ['c']},
        }
        segs = segments.segment(g, max_lines=20, penalty=0.1)
        self.assertEqual([s['entities'] for s in segs], [['a', 'b'], ['c', 'd']])

    def test_plan_places_private_and_shared_helpers_and_moves_overloads_together(self):
        m = 'CXX_METHOD'
        g = {
            'h': {'line': 1, 'end': 2, 'helper': True, 'kind': 'FUNCTION_DECL', 'refs': []},
            'f': {'line': 3, 'end': 4, 'helper': True, 'kind': 'FUNCTION_DECL', 'refs': []},
            'f@5': {'line': 5, 'end': 6, 'helper': True, 'kind': 'FUNCTION_DECL', 'refs': []},
            'x': {'line': 10, 'end': 20, 'helper': False, 'kind': m, 'refs': ['h', 'f']},
            'y': {'line': 21, 'end': 30, 'helper': False, 'kind': m, 'refs': ['f@5']},
        }
        plan, _ = segments.plan(g, [['x'], ['y'], []], {'0': 'one', '1': 'two', '2': None}, 'support', {'source': 's.cpp'})
        groups = {grp['stem']: grp for grp in plan['groups']}
        self.assertEqual(groups['one']['private'], ['h'])
        self.assertEqual(sorted(groups['support']['entities']), ['f', 'f@5'])
        self.assertEqual(plan['source'], 's.cpp')

    def test_free_functions_are_segmented(self):
        g = {
            'f': {'line': 1, 'end': 10, 'helper': False, 'kind': 'FUNCTION_DECL', 'refs': []},
            'h': {'line': 11, 'end': 12, 'helper': True, 'kind': 'FUNCTION_DECL', 'refs': []},
            'g': {'line': 13, 'end': 20, 'helper': False, 'kind': 'FUNCTION_DECL', 'refs': ['h']},
        }
        segs = segments.segment(g, max_lines=10, penalty=1.0)
        self.assertEqual([s['entities'] for s in segs], [['f'], ['g']])

    def test_plan_cli_reports_stems_over_the_ceiling(self):
        g = {
            'h': {'line': 1, 'end': 900, 'helper': True, 'kind': 'FUNCTION_DECL', 'refs': []},
            'x': {'line': 901, 'end': 1000, 'helper': False, 'kind': 'FUNCTION_DECL', 'refs': ['h']},
        }
        with tempfile.TemporaryDirectory() as d:
            for name, obj in (('g.json', g), ('s.json', [['x'], []]), ('n.json', {'0': 'one', '1': None})):
                Path(d, name).write_text(json.dumps(obj))
            out = _cli(['plan', 'g.json', 's.json', 'n.json', '--support', 'support', '--ceiling', '1000'], d)
        self.assertEqual(out['over_ceiling'], {'one': 1150})

    def test_oversized_support_group_is_split_cohesively(self):
        g = {
            'a1': {'line': 1, 'end': 400, 'helper': True, 'kind': 'FUNCTION_DECL', 'refs': ['a2']},
            'a2': {'line': 401, 'end': 800, 'helper': True, 'kind': 'FUNCTION_DECL', 'refs': ['a1']},
            'b1': {'line': 801, 'end': 1200, 'helper': True, 'kind': 'FUNCTION_DECL', 'refs': ['b2']},
            'b2': {'line': 1201, 'end': 1600, 'helper': True, 'kind': 'FUNCTION_DECL', 'refs': ['b1']},
            'x': {'line': 1601, 'end': 1610, 'helper': False, 'kind': 'CXX_METHOD', 'refs': ['a1', 'b1']},
            'y': {'line': 1611, 'end': 1620, 'helper': False, 'kind': 'CXX_METHOD', 'refs': ['a2', 'b2']},
        }
        plan, sizes = segments.plan(g, [['x'], ['y'], []], {'0': 'one', '1': 'two', '2': None}, 'support', {}, support_max=1000)
        groups = {grp['stem']: grp['entities'] for grp in plan['groups']}
        self.assertEqual(groups['support_1'], ['a1', 'a2'])
        self.assertEqual(groups['support_2'], ['b1', 'b2'])
        self.assertNotIn('support', sizes)
        self.assertEqual(sizes['support_1'], 800)

    def test_plan_keeps_the_constructor_segment_in_the_source(self):
        g = {
            'h': {'line': 1, 'end': 2, 'helper': True, 'kind': 'FUNCTION_DECL', 'refs': []},
            'C': {'line': 3, 'end': 10, 'helper': False, 'kind': 'CONSTRUCTOR', 'refs': ['h']},
            'x': {'line': 11, 'end': 20, 'helper': False, 'kind': 'CXX_METHOD', 'refs': []},
        }
        plan, sizes = segments.plan(g, [['x'], ['C']], {'0': 'one', '1': 'two'}, 'support', {})
        self.assertEqual([grp['stem'] for grp in plan['groups']], ['one'])
        self.assertEqual(sizes['(source)'], 10)

    def test_plan_keeps_segments_named_null_in_the_source(self):
        g = {
            'C': {'line': 1, 'end': 10, 'helper': False, 'kind': 'CONSTRUCTOR', 'refs': []},
            'x': {'line': 11, 'end': 20, 'helper': False, 'kind': 'CXX_METHOD', 'refs': []},
        }
        plan, _ = segments.plan(g, [['C'], ['x']], {'0': 'one', '1': None}, 'support', {})
        self.assertEqual([grp['stem'] for grp in plan['groups']], ['one'])

    def test_plan_sends_records_to_the_support_header(self):
        g = {
            'Outer::Inner': {'line': 1, 'end': 5, 'helper': False, 'kind': 'STRUCT_DECL', 'refs': []},
            'x': {'line': 10, 'end': 20, 'helper': False, 'kind': 'CXX_METHOD', 'refs': ['Outer::Inner']},
            'y': {'line': 21, 'end': 30, 'helper': False, 'kind': 'CXX_METHOD', 'refs': ['Outer::Inner']},
        }
        plan, _ = segments.plan(g, [['x'], ['y'], []], {'0': 'one', '1': 'two', '2': None}, 'support', {})
        groups = {grp['stem']: grp for grp in plan['groups']}
        self.assertEqual(groups['support']['entities'], ['Outer::Inner'])
        self.assertEqual(groups['one']['source_only'], ['x'])

    def test_register_inserts_after_anchor_idempotently(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, 'src'))
            for n in ('part_a.cpp', 'part_a.hpp', 'part_b.cpp'):
                open(os.path.join(d, 'src', n), 'w').close()
            Path(os.path.join(d, 'CMakeLists.txt')).write_text('add_library(x\n\tsrc/main.cpp\n\tsrc/other.cpp\n)\n')
            spec = {'dir': 'src', 'prefix': 'part_',
                    'lists': [{'file': 'CMakeLists.txt', 'anchor': 'src/main.cpp', 'entry': 'src/{name}', 'kinds': ['.cpp']}]}
            register.run(d, spec)
            register.run(d, spec)
            text = Path(d, 'CMakeLists.txt').read_text()
            self.assertEqual(text, 'add_library(x\n\tsrc/main.cpp\n\tsrc/part_a.cpp\n\tsrc/part_b.cpp\n\tsrc/other.cpp\n)\n')

    def test_register_resolves_lists_against_project_root(self):
        # Sources under a monorepo subdirectory: lists are relative to project_root, not the git root.
        plan = {'_dir': '/repo/plans', 'source': '../code/p/src/a.cpp', 'project_root': '../code', 'register': {}}
        self.assertEqual(register.resolve_root(plan), os.path.realpath('/repo/code'))
        plan['register'] = {'root': '../code/p'}
        self.assertEqual(register.resolve_root(plan), os.path.realpath('/repo/code/p'))

    def test_register_reports_a_missing_list_without_a_traceback(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, 'src'))
            spec = {'dir': 'src', 'prefix': 'x_', 'lists': [{'file': 'proj/CMakeLists.txt', 'anchor': 'a', 'entry': '{name}'}]}
            Path(d, 'spec.json').write_text(json.dumps(spec))
            env = dict(os.environ, PYTHONPATH=str(SCRIPTS), PYTHONDONTWRITEBYTECODE='1')
            res = subprocess.run([sys.executable, '-B', '-m', 'clang_split', 'register', d, 'spec.json'],
                                 cwd=d, env=env, capture_output=True, text=True)
        self.assertEqual(res.returncode, 2)
        self.assertNotIn('Traceback', res.stderr)
        error = json.loads(res.stdout)['error']
        self.assertIn('proj/CMakeLists.txt', error)
        self.assertIn('project_root', error)

    def test_own_header_is_recognized_by_stem(self):
        self.assertTrue(own_header('<snaptrack/flow/SnaptrackFlow.hpp>', '/x/src/SnaptrackFlow.cpp'))
        self.assertTrue(own_header('"widget.h"', 'widget.cpp'))
        self.assertTrue(own_header('<lib/Flow.hpp>', 'FlowPolicy.cpp', first=True))
        self.assertTrue(own_header('"flow.hpp"', 'flow_policy.cpp', first=True))
        self.assertFalse(own_header('<lib/Flow.hpp>', 'FlowPolicy.cpp'))
        self.assertFalse(own_header('"flowing.hpp"', 'flow.cpp', first=True))
        self.assertFalse(own_header('<flow>', 'flow.cpp'))

    def test_plan_support_inline_marks_support_groups_header_only(self):
        g = {
            'h': {'line': 1, 'end': 2, 'helper': True, 'kind': 'FUNCTION_DECL', 'refs': []},
            'x': {'line': 10, 'end': 20, 'helper': False, 'kind': 'CXX_METHOD', 'refs': ['h']},
            'y': {'line': 21, 'end': 30, 'helper': False, 'kind': 'CXX_METHOD', 'refs': ['h']},
        }
        names = {'0': 'one', '1': 'two', '2': None}
        plan, _ = segments.plan(g, [['x'], ['y'], []], names, 'FlowSupport', {}, support_inline=True)
        groups = {grp['stem']: grp for grp in plan['groups']}
        self.assertTrue(groups['FlowSupport']['inline'])
        self.assertNotIn('detail_namespace', groups['FlowSupport'])
        self.assertFalse(groups['one'].get('inline'))
        self.assertEqual(segments.cross_tu(g, plan), [])
        plan, _ = segments.plan(g, [['x'], ['y'], []], names, 'FlowSupport', {}, support_inline=True, detail_namespace='fs')
        self.assertEqual(plan['groups'][0]['detail_namespace'], 'fs')
        self.assertEqual(snake('FlowSupport') + '_detail', 'flow_support_detail')
        self.assertEqual(snake('HTTPFlow_2'), 'http_flow_2')

    def test_cross_tu_lists_calls_a_plan_moves_between_files(self):
        g = {
            'h': {'line': 1, 'end': 2, 'helper': True, 'kind': 'FUNCTION_DECL', 'refs': []},
            'x': {'line': 10, 'end': 20, 'helper': False, 'kind': 'CXX_METHOD', 'refs': ['h', 'y']},
            'y': {'line': 21, 'end': 30, 'helper': False, 'kind': 'CXX_METHOD', 'refs': ['h']},
        }
        plan, _ = segments.plan(g, [['x'], ['y'], []], {'0': 'one', '1': 'two', '2': None}, 'support', {})
        calls = {(c['caller'], c['callee']) for c in segments.cross_tu(g, plan)}
        self.assertEqual(calls, {('x', 'h'), ('x', 'y'), ('y', 'h')})

    def test_frames_ignore_cursors_outside_the_source(self):
        # A reference inside an entity can sit in an included header, past the source's last line.
        def cursor(name, line):
            return types.SimpleNamespace(location=types.SimpleNamespace(file=types.SimpleNamespace(name=name), line=line))
        frames = condition_frames([b'#if A', b'a', b'#endif'])
        self.assertEqual(frames_at(frames, cursor('/x/src.cpp', 2), '/x/src.cpp'), ('#if A',))
        self.assertEqual(frames_at(frames, cursor('/x/Public.hpp', 949), '/x/src.cpp'), ())
        self.assertEqual(frames_at(frames, cursor('/x/src.cpp', 949), '/x/src.cpp'), ())

    def test_ns_wrap_shares_namespace_prefixes(self):
        text = ns_wrap([(('a', 'b'), (), '\t\tx;'), (('a', 'd'), (), '\t\ty;')], '\t', 0, 1)
        self.assertEqual(text, 'namespace a {\n\tnamespace b {\n\t\tx;\n\t}\n\n\tnamespace d {\n\t\ty;\n\t}\n}')

    def test_unmark_turns_marks_into_qualifiers(self):
        self.assertEqual(unmark('a(/*clang-split-qualify:x_detail*/f(1))'), 'a(x_detail::f(1))')
        self.assertEqual(unmark(b'/*clang-split-qualify:d*/T t;'), b'd::T t;')

    def test_register_requires_a_unique_anchor(self):
        with tempfile.TemporaryDirectory() as d:
            Path(os.path.join(d, 'CMakeLists.txt')).write_text('nothing\n')
            spec = {'dir': '.', 'prefix': 'zz', 'lists': [{'file': 'CMakeLists.txt', 'anchor': 'src/main.cpp', 'entry': '{name}'}]}
            with self.assertRaises(SystemExit):
                register.run(d, spec)


@unittest.skipIf(_object_toolchain_problem(), _object_toolchain_problem() or '')
class XtuGateTests(unittest.TestCase):
    """The gate on objects of two files that were one translation unit."""

    def compile(self, d, name, text):
        Path(d, name + '.cpp').write_text(text)
        _run(['c++', '-std=c++17', '-O0', '-c', name + '.cpp', '-o', name + '.o'], d)
        return os.path.join(d, name + '.o')

    def test_gate_reports_a_call_into_a_sibling_and_passes_inline_helpers(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'helpers.hpp').write_text('#pragma once\ninline int twice(int v) { return v * 2; }\n')
            a = self.compile(d, 'a', '#include "helpers.hpp"\nint other(int);\nint one(int v) { return twice(v) + other(v); }\n')
            b = self.compile(d, 'b', '#include "helpers.hpp"\nint other(int v) { return twice(v) + 1; }\n')
            res = xtu.gate([a, b])
            self.assertEqual(res['count'], 1)
            self.assertEqual(res['cross_tu'][0]['demangled'], 'other(int)')
            self.assertEqual(xtu.gate([a, b], allow=[r'^other\(']).get('count'), 0)
            out = _cli(['xtu-gate', a, b], d, expect=1)
            self.assertEqual(out['count'], 1)
            b2 = self.compile(d, 'c', '#include "helpers.hpp"\nint unrelated(int v) { return twice(v); }\n')
            self.assertEqual(_cli(['xtu-gate', a, b2], d)['count'], 0)


PLAN = {
    'source': 'src/widget.cpp',
    'build': 'build-on',
    'alt_builds': ['build-off'],
    'guard_prefix': 'DEMO_',
    'guard_style': 'path',
    'groups': [{
        'stem': 'shapes', 'doc': 'Shapes the demo reports on.',
        'entities': ['report_count', 'platform_text', 'sum_of', 'square', 'Shape', 'Widget', 'Step'],
        'private': ['twice', 'describe@27', 'describe'],  # deliberately not in source order
    }, {
        'stem': 'shapes_counter', 'header': False, 'entities': [], 'source_only': ['~Counter', 'next'],
    }],
    'register': {'dir': 'src', 'prefix': 'shapes',
                 'lists': [{'file': 'CMakeLists.txt', 'anchor': 'src/widget.cpp', 'entry': 'src/{name}', 'kinds': ['.cpp']}]},
}


# Zero overhead: shared helpers go to a header-only inline group, the rest to a
# .cpp group whose callers all sit in the same file.
FLOW_PLAN = {
    'source': 'src/flow.cpp',
    'build': 'build-on',
    'alt_builds': ['build-off'],
    'project_root': '.',
    'groups': [{
        'stem': 'flow_support', 'inline': True, 'doc': 'Helpers shared by the flow sources.',
        'entities': ['weight', 'clamp_level', 'clamp_level@48'],
    }, {
        'stem': 'flow_total', 'header': False, 'entities': [], 'private': ['tally_calls', 'Tally'], 'source_only': ['flow_total'],
    }],
    'register': {'dir': 'src', 'prefix': 'flow_',
                 'lists': [{'file': 'CMakeLists.txt', 'anchor': 'src/flow.cpp', 'entry': 'src/{name}', 'kinds': ['.cpp']}]},
}


# Public definitions in a named namespace, private helpers in a global anonymous
# namespace that reaches it through a using-directive.
TIMELINE_PLAN = {
    'source': 'src/timeline.cpp',
    'build': 'build-on',
    'groups': [{'stem': 'timeline_first', 'header': False, 'entities': [], 'private': ['scaled'], 'source_only': ['first']}],
    'register': {'dir': 'src', 'prefix': 'timeline_',
                 'lists': [{'file': 'CMakeLists.txt', 'anchor': 'src/timeline.cpp', 'entry': 'src/{name}', 'kinds': ['.cpp']}]},
}


@unittest.skipIf(_toolchain_problem(), _toolchain_problem() or '')
class CorpusTests(unittest.TestCase):
    """One split of the corpus, checked by text and by building both configurations."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = cls.root = Path(cls.tmp.name) / 'corpus'
        shutil.copytree(CORPUS, root)
        _run(['git', 'init', '-q'], root)
        _run(['git', 'add', '-A'], root)
        _run(['git', '-c', 'user.email=t@example.invalid', '-c', 'user.name=t', 'commit', '-qm', 'base'], root)
        for build, flag in (('build-on', 'ON'), ('build-off', 'OFF')):
            testing = 'ON' if flag == 'OFF' else 'OFF'
            _run(['cmake', '-S', '.', '-B', build, f'-DDEMO_FEATURE={flag}', f'-DDEMO_TESTING={testing}',
                  '-DCMAKE_EXPORT_COMPILE_COMMANDS=ON'], root)
        cls.baseline = {b: cls.build_and_run(b) for b in ('build-on', 'build-off')}
        cls.graph = _cli(['analyze', 'src/widget.cpp', '--build', 'build-on', '--alt-build', 'build-off'], root)
        (root / 'plan.json').write_text(json.dumps(PLAN))
        cls.report = _cli(['extract', 'plan.json', '--write'], root)
        cls.header = (root / 'src/shapes.hpp').read_text()
        cls.source = (root / 'src/shapes.cpp').read_text()
        cls.prune = _cli(['prune-includes', 'plan.json', '--write'], root)
        cls.rest = (root / 'src/widget.cpp').read_text()
        cls.flow_graph = _cli(['analyze', 'src/flow.cpp', '--build', 'build-on', '--alt-build', 'build-off'], root)
        (root / 'flow_plan.json').write_text(json.dumps(FLOW_PLAN))
        cls.flow_report = _cli(['extract', 'flow_plan.json', '--write'], root)
        cls.flow_prune = _cli(['prune-includes', 'flow_plan.json', '--write'], root)
        cls.ipp_list = _cli(['ipp', 'src/flow.hpp', '--build', 'build-on'], root)
        cls.ipp = _cli(['ipp', 'src/flow.hpp', '--build', 'build-on', '--all', '--write'], root)
        (root / 'timeline_plan.json').write_text(json.dumps(TIMELINE_PLAN))
        cls.timeline_report = _cli(['extract', 'timeline_plan.json', '--write'], root)
        cls.timeline = (root / 'src/timeline_first.cpp').read_text()
        cls.flow = {n: (root / 'src' / n).read_text() for n in ('flow.cpp', 'flow_total.cpp', 'flow_support.hpp', 'flow.hpp', 'flow.ipp')}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def build_and_run(cls, build):
        # A failed build must fail here; never run a stale binary.
        _run(['cmake', '--build', build], cls.root)
        return _run([str(cls.root / build / 'demo')], cls.root).stdout

    def test_behavior_is_preserved_in_both_configurations(self):
        for build in ('build-on', 'build-off'):
            _run(['cmake', '-S', '.', '-B', build], self.root)
            self.assertEqual(self.build_and_run(build), self.baseline[build], build)
        self.assertIn('feature', self.baseline['build-on'])
        self.assertIn('plain', self.baseline['build-off'])

    def test_generic_lambda_helper_found_by_text(self):
        self.assertIn('twice', self.graph['Widget']['refs'])
        self.assertIn('describe@27', self.graph['Widget']['refs'])

    def test_header_keeps_declarations_only(self):
        self.assertNotIn('return "widget:"', self.header)
        self.assertIn('explicit Widget(std::string label, int scale = 1);', self.header)
        self.assertIn('std::string name() const override;', self.header)
        self.assertIn('[[nodiscard]] virtual int area() const;', self.header)
        self.assertIn('virtual ~Shape() = default;', self.header)
        self.assertIn('int scaled(int value) const;', self.header)
        self.assertIn('#ifndef DEMO_SRC_SHAPES_HPP', self.header)

    def test_default_args_with_shift_tokens_stay_in_header_only(self):
        self.assertIn('rows = std::vector<std::vector<int>>{{1, 2}, {3}}, int bias = square(2));', self.header)
        self.assertIn('int Widget::fold(std::vector<std::vector<int>> rows, int bias) {', self.source)

    def test_definitions_drop_specifiers_and_qualify_nested_types(self):
        self.assertIn('Widget::Widget(std::string label, int scale)\n\t\t: label_(std::move(label))', self.source)
        self.assertIn('std::string Widget::name() const {', self.source)
        self.assertIn('int Shape::area() const {', self.source)
        self.assertIn('int Widget::Options::scaled(int value) const {', self.source)
        for word in ('override', 'virtual', 'nodiscard', 'explicit'):
            self.assertNotIn(word, self.source)

    def test_deduced_return_and_constexpr_stay_in_header(self):
        self.assertIn('inline auto sum_of(const std::vector<int>& values) {', self.header)
        self.assertIn('constexpr int square(int value) {', self.header)
        self.assertNotIn('sum_of(const', self.source)

    def test_mutable_namespace_variable_becomes_inline_in_header(self):
        self.assertIn('inline int report_count = 0;', self.header)

    def test_conditional_initializer_moves_whole(self):
        self.assertIn('platform_text =\n#if defined(__APPLE__)\n\t\t"apple";\n#else\n\t\t"other";\n#endif', self.header)
        self.assertNotIn('#else', self.rest)

    def test_header_less_group_includes_the_declaring_header(self):
        counter = (self.root / 'src/shapes_counter.cpp').read_text()
        self.assertIn('#include "widget.hpp"', counter)
        self.assertIn('int Counter::next() {', counter)
        self.assertIn('Counter::~Counter() = default;', counter)
        self.assertIn('#include "shapes.hpp"', counter)
        self.assertNotIn('= default', self.rest)

    def test_out_of_line_nested_type_is_outlined_with_full_qualifier(self):
        self.assertIn('struct Counter::Step {\n\t\tint by() const;\n\t};', self.header)
        self.assertIn('int Counter::Step::by() const {', self.source)

    def test_reaches_types_through_the_sources_own_includes(self):
        self.assertIn('#include "palette.hpp"', self.source)
        self.assertNotIn('color.hpp', self.source + self.header)

    def test_guarded_source_include_stays_guarded_where_it_lands(self):
        self.assertIn('#if defined(DEMO_TESTING)\n\t#include <atomic>\n#endif', self.source)
        self.assertNotIn('#include <atomic>', self.header)

    def test_namespace_alias_is_redeclared_where_spelled(self):
        self.assertIn('namespace text = std;', self.source)
        self.assertNotIn('namespace text', self.header)

    def test_orphaned_dividers_are_dropped(self):
        self.assertNotIn('---- shapes ----', self.rest)
        self.assertIn('---- demo ----', self.rest)

    def test_prune_collapses_blank_runs(self):
        self.assertNotIn('\n\n\n', self.rest)

    def test_anonymous_namespace_members_still_segment(self):
        g = _cli(['analyze', 'src/catalog.cpp', '--build', 'build-on'], self.root)
        self.assertTrue(g['Catalog']['helper'])
        self.assertFalse(g['size']['helper'])
        segs = segments.segment(g, max_lines=4)
        self.assertEqual([s['entities'] for s in segs], [['size'], ['twice'], ['catalog_size']])

    def test_conditional_branches_move_with_their_code(self):
        self.assertIn('#if DEMO_FEATURE\n\t\tout << " feature";\n#else', self.source)

    def test_macro_tested_in_directive_includes_its_header(self):
        self.assertIn('#if DEMO_VERBOSE', self.source)
        self.assertIn('#include "config.hpp"', self.source)

    def test_helpers_and_both_overloads_are_private_to_the_new_source(self):
        self.assertEqual(self.source.count('std::string describe('), 2)
        self.assertIn('namespace {', self.source)
        self.assertNotIn('describe', self.rest)

    def test_private_helpers_keep_source_order_whatever_the_plan_order(self):
        positions = [self.source.index(s) for s in ('std::string describe(int', 'std::string describe(const', 'int twice(')]
        self.assertEqual(positions, sorted(positions))

    def test_remaining_source_keeps_own_header_platform_include_and_new_header(self):
        self.assertIn('#include "widget.hpp"', self.rest)
        self.assertIn('#include "shapes.hpp"', self.rest)
        self.assertIn('#if defined(_WIN32)\n\t#include <windows.h>\n#endif', self.rest)
        self.assertNotIn('#include "config.hpp"', self.rest)
        self.assertIn('<numeric>', self.prune['dropped'])

    def test_registration_added_the_new_source_once(self):
        cmake = (self.root / 'CMakeLists.txt').read_text()
        self.assertEqual(cmake.count('src/shapes.cpp'), 1)
        self.assertEqual(cmake.count('src/shapes_counter.cpp'), 1)
        self.assertNotIn('shapes.hpp', cmake)

    def test_calls_resolve_to_the_selected_overload(self):
        g = self.flow_graph
        kind_overload = next(k for k in g if k.startswith('to_string@'))
        self.assertIn('to_string', g['push_diagnostic']['refs'])
        self.assertNotIn(kind_overload, g['push_diagnostic']['refs'])
        self.assertEqual(sorted(r for r in g['label_of']['refs'] if r.startswith('to_string')), ['to_string', kind_overload])

    def test_qualified_call_resolves_to_the_definition(self):
        definition = next(k for k in self.flow_graph if k.startswith('clamp_level@'))
        self.assertEqual(definition, 'clamp_level@48')  # FLOW_PLAN names it
        self.assertIn(definition, self.flow_graph['weight']['refs'])

    def test_prune_keeps_the_sources_own_header(self):
        self.assertIn('#include <flow.hpp>', self.flow['flow.cpp'])
        self.assertNotIn('<flow.hpp>', self.flow_prune['dropped'])

    def test_inline_group_writes_whole_inline_definitions_and_no_source(self):
        header = self.flow['flow_support.hpp']
        self.assertFalse((self.root / 'src/flow_support.cpp').exists())
        self.assertIn('namespace flow_support_detail {', header)
        self.assertIn('inline int weight(int value) {\n\t\t\treturn flow_math::clamp_level(value) * 2;', header)
        self.assertIn('namespace flow_math {\n\t\tinline int clamp_level(int value) {', header)
        self.assertLess(header.index('int clamp_level(int value);'), header.index('inline int weight'))

    def test_inline_group_call_sites_are_qualified(self):
        self.assertIn('std::to_string(flow_support_detail::weight(3))', self.flow['flow.cpp'])
        total = self.flow['flow_total.cpp']
        self.assertIn('tally.add(flow_support_detail::weight(1));', total)
        self.assertIn('[](auto value) { return flow_support_detail::weight(value) * 2; }', total)
        self.assertIn('#include "flow_support.hpp"', total)
        self.assertIn('namespace {\n\t\tint tally_calls = 0;', total)
        for text in self.flow.values():
            self.assertNotIn('clang-split-qualify', text)

    def test_zero_overhead_gate_passes_for_the_inline_split(self):
        _run(['cmake', '-S', '.', '-B', 'build-on'], self.root)
        _run(['cmake', '--build', 'build-on'], self.root)
        out = _cli(['xtu-gate', '--build', 'build-on', 'src/flow.cpp', 'src/flow_total.cpp'], self.root)
        self.assertEqual(out['cross_tu'], [])
        self.assertEqual(len(out['objects']), 2)

    def test_ipp_moves_header_bodies_and_keeps_constexpr(self):
        stays = {c['key']: c.get('stays') for c in self.ipp_list['candidates']}
        self.assertIn('constexpr', stays['Meter::base'])
        self.assertEqual(sorted(self.ipp['moved']), ['Meter::doubled', 'Meter::tripled', 'meter_sum'])
        hpp, ipp = self.flow['flow.hpp'], self.flow['flow.ipp']
        self.assertIn('int doubled() const;', hpp)
        self.assertIn('constexpr int base() const {', hpp)
        self.assertIn('[[nodiscard]] inline int meter_sum(const Meter& meter);', hpp)
        self.assertIn('#include "flow.ipp"\n\n#endif', hpp)
        self.assertNotIn('level * 3', hpp)
        self.assertIn('inline int Meter::doubled() const {\n\t\treturn level * 2;', ipp)
        self.assertIn('inline int Meter::tripled() const {', ipp)
        self.assertIn('inline int meter_sum(const Meter& meter) {', ipp)
        self.assertIn('#ifndef DEMO_FLOW_IPP', ipp)

    def test_moved_definitions_keep_their_named_namespace(self):
        self.assertIn('namespace demo::timeline {', self.timeline)
        self.assertLess(self.timeline.index('namespace demo::timeline {'), self.timeline.index('int first() {'))

    def test_using_directive_follows_private_helpers(self):
        self.assertIn('namespace {\n\t\tusing namespace demo::timeline;\n', self.timeline)
        self.assertLess(self.timeline.index('using namespace'), self.timeline.index('int scaled(int value)'))
        self.assertIn('\n\t\tint scaled(int value) {', self.timeline)

    def test_class_segmentation_before_outlining(self):
        base = Path(self.tmp.name) / 'pristine'
        if not base.exists():
            shutil.copytree(CORPUS, base)
            _run(['git', 'init', '-q'], base)
            _run(['cmake', '-S', '.', '-B', 'b', '-DCMAKE_EXPORT_COMPILE_COMMANDS=ON'], base)
        g = _cli(['analyze', 'src/widget.cpp', '--build', 'b', '--class-line', '75'], base)
        self.assertIn('report', g)
        self.assertIn('name', g['report']['refs'])
        segs = segments.segment(g, max_lines=12, penalty=1.0)
        self.assertTrue(all(s['lines'] <= 12 or len(s['entities']) == 1 for s in segs))


if __name__ == '__main__':
    unittest.main()
