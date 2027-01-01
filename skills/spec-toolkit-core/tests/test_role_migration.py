"""Public migration regressions with disposable consumers and frozen prior outputs."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import test_render_runtime_adapters as adapter_tests
from test_render_runtime_adapters import VALIDATOR_MODULE, ROUTING, PROJECT

renderer = VALIDATOR_MODULE.renderer


class RoleMigrationTests(adapter_tests.MaskPathsFixture, unittest.TestCase):
    run_renderer = adapter_tests.RenderRuntimeAdaptersTests.run_renderer

    def legacy(self, root):
        result = self.run_renderer(root)
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest_path = root / '.mask/generated/implement-rfc/runtime-adapters.json'
        manifest = json.loads(manifest_path.read_text())
        for item in list(manifest['files']):
            path = root / item['path']
            if path.stem == 'sdd-integrator':
                path.unlink()
                manifest['files'].remove(item)
                continue
            name = path.stem
            old = {'sdd-worker': 'rfc-worker-routine', 'sdd-worker-deep': 'rfc-worker',
                   'sdd-reviewer-critical': 'rfc-critical-reviewer'}.get(name, renderer.PREVIOUS_NAMES[name])
            if old:
                content = path.read_text().replace(name, old) + '\n# old generation\n'
                # Delay publication to avoid the overlapping worker destination.
                item['old_path'] = str(path)
                item['content'] = content
                item['path'] = str(path.with_name(old + path.suffix).relative_to(root))
                item['sha256'] = hashlib.sha256(content.encode()).hexdigest()
        for item in manifest['files']:
            if 'old_path' in item:
                Path(item.pop('old_path')).unlink()
        for item in manifest['files']:
            if 'content' in item:
                (root / item['path']).write_text(item.pop('content'))
        manifest['assignments'] = {'rfc-worker': 'deep', 'rfc-worker-routine': 'standard',
                                   'rfc-critical-reviewer': 'critical'}
        manifest_path.write_text(json.dumps(manifest))
        return manifest_path

    def snapshot(self, root):
        return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*')
                if p.is_file() and not p.is_symlink() and '.git' not in p.parts}

    def historical_max_turn_run(self, root):
        run = root / '.mask/generated/implement-rfc/runs/historical'
        run.mkdir(parents=True)
        order = {
            'run_id': 'historical',
            'tasks': [{'id': 'worker', 'kind': 'agent'}],
        }
        (run / 'order.json').write_text(json.dumps(order))
        outer = [
            {'task_id': '__run__', 'event': 'admitted'},
            {'task_id': 'worker', 'event': 'dispatch_intent',
             'attempt_id': 'worker-1'},
            {'task_id': 'worker', 'event': 'running', 'attempt_id': 'worker-1',
             'driver_session_id': 'session-1', 'driver_turn_id': 'turn-1'},
            {'task_id': 'worker', 'event': 'completion_unknown',
             'attempt_id': 'worker-1', 'report_path': None,
             'semantic_acceptance': 'not_decided_by_runner'},
        ]
        lifecycle = [
            {'run_id': 'historical', 'task_id': 'worker', 'attempt_id': 'worker-1',
             'sequence': 0, 'event': 'dispatch_intent'},
            {'run_id': 'historical', 'task_id': 'worker', 'attempt_id': 'worker-1',
             'sequence': 1, 'event': 'native_identity',
             'driver_session_id': 'session-1', 'driver_turn_id': 'turn-1'},
            {'run_id': 'historical', 'task_id': 'worker', 'attempt_id': 'worker-1',
             'sequence': 2, 'event': 'dispatched',
             'driver_session_id': 'session-1', 'driver_turn_id': 'turn-1'},
            {'run_id': 'historical', 'task_id': 'worker', 'attempt_id': 'worker-1',
             'sequence': 3, 'event': 'execution_failed', 'reason': 'max_turns',
             'native_event_id': 'event-1'},
            {'run_id': 'historical', 'task_id': 'worker', 'attempt_id': 'worker-1',
             'sequence': 4, 'event': 'native_event_handled',
             'native_event_id': 'event-1'},
        ]
        (run / 'events.jsonl').write_text(
            ''.join(json.dumps(record) + '\n' for record in outer)
        )
        (run / 'lifecycle.jsonl').write_text(
            ''.join(json.dumps(record) + '\n' for record in lifecycle)
        )
        return run, order, outer, lifecycle

    def test_clean_retirement_check_purity_and_repeat(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.legacy(root)
            before = self.snapshot(root)
            self.assertEqual(self.run_renderer(root, '--check').returncode, 1)
            self.assertEqual(before, self.snapshot(root))
            result = self.run_renderer(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            for old in renderer.RETIRED_ROLES:
                self.assertFalse((root / f'.codex/agents/{old}.toml').exists())
                self.assertFalse((root / f'.claude/agents/{old}.md').exists())
            after = self.snapshot(root)
            self.assertEqual(self.run_renderer(root).returncode, 0)
            self.assertEqual(self.run_renderer(root, '--check').returncode, 0)
            self.assertEqual(after, self.snapshot(root))

    def test_conflicts_preflight_entire_set(self):
        for name in ('rfc-worker', 'rfc-worker-routine', 'rfc-critical-reviewer', 'rfc-worker-deep', 'sdd-scout'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp); self.legacy(root)
                path = root / f'.codex/agents/{name}.toml'
                path.write_text((path.read_text() if path.exists() else '') + '# user edit\n')
                before = self.snapshot(root)
                result = self.run_renderer(root)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(before, self.snapshot(root))

    def test_retired_symlink_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.legacy(root)
            path = root / '.codex/agents/rfc-worker-routine.toml'
            content = path.read_bytes(); path.unlink()
            outside = root / 'user.txt'; outside.write_bytes(content); path.symlink_to(outside)
            before = self.snapshot(root)
            self.assertEqual(self.run_renderer(root).returncode, 2)
            self.assertTrue(path.is_symlink()); self.assertEqual(before, self.snapshot(root))

    def test_interrupted_publication_is_detected_and_retryable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.legacy(root)
            original = renderer.write_or_check
            count = 0
            def crash(path, content, check):
                nonlocal count
                count += 1
                if count == 5:
                    raise OSError('simulated interruption')
                return original(path, content, check)
            with mock.patch.object(renderer, 'write_or_check', side_effect=crash), mock.patch(
                    'sys.argv', ['render_runtime_adapters.py', '--repo-root', str(root)]):
                with self.assertRaises(OSError):
                    renderer.main()
            pending = root / '.mask/generated/implement-rfc/runtime-adapters.pending.json'
            self.assertTrue(pending.exists())
            before = self.snapshot(root)
            self.assertEqual(self.run_renderer(root, '--check').returncode, 1)
            self.assertEqual(before, self.snapshot(root))
            result = self.run_renderer(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(pending.exists())
            self.assertEqual(self.run_renderer(root, '--check').returncode, 0)

    def test_common_specific_and_critical_addenda(self):
        roles = renderer.validate_roles(renderer.load_json(renderer.Path(__file__).resolve().parents[1] / 'config/roles.json'))
        project = {**PROJECT, 'role_addenda': {'rfc-worker': ['common'],
            'rfc-worker-routine': ['common', 'legacy standard only'],
            'rfc-worker-deep': ['deep only'], 'rfc-critical-reviewer': ['legacy review'],
            'rfc-reviewer-critical': ['legacy review', 'new review'],
            'sdd-worker': ['common', 'current common'], 'sdd-reviewer-critical': ['current review']}}
        for name in ('sdd-worker', 'sdd-worker-deep', 'sdd-reviewer-critical'):
            lines = renderer.rendered_role_instructions(name, roles[name], {'model': 'fixture', 'effort': 'low'}, project)
            if name.startswith('sdd-worker'):
                self.assertEqual(lines.count('common'), 1)
                self.assertIn('current common', lines)
                self.assertEqual('legacy standard only' in lines, name == 'sdd-worker')
                self.assertEqual('deep only' in lines, name == 'sdd-worker-deep')
            else:
                self.assertEqual(lines.count('legacy review'), 1)
                self.assertIn('new review', lines)
                self.assertIn('current review', lines)

    def test_active_frozen_order_blocks_until_collected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.legacy(root)
            run = root / '.mask/generated/implement-rfc/runs/old'; run.mkdir(parents=True)
            order = {'tasks': [{'id': 'worker', 'kind': 'agent',
                              'route': {'role': 'rfc-worker', 'model': 'old', 'effort': 'high'}}]}
            (run / 'order.json').write_text(json.dumps(order))
            (run / 'events.jsonl').write_text('{"task_id":"worker","event":"admitted"}\n')
            before = self.snapshot(root)
            result = self.run_renderer(root)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn('active assignments', result.stderr)
            self.assertEqual(before, self.snapshot(root))
            (run / 'events.jsonl').write_text('{"task_id":"worker","event":"collected"}\n')
            self.assertEqual(self.run_renderer(root).returncode, 0)
            self.assertEqual(json.loads((run / 'order.json').read_text()), order)

    def test_handled_native_max_turn_failure_releases_historical_assignment(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.legacy(root)
            run, _, _, _ = self.historical_max_turn_run(root)
            journals = {name: (run / name).read_bytes()
                        for name in ('order.json', 'events.jsonl', 'lifecycle.jsonl')}
            result = self.run_renderer(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(journals, {name: (run / name).read_bytes()
                                       for name in journals})

    def test_uncertain_native_failure_evidence_keeps_assignment_active(self):
        cases = {
            'missing handled': lambda order, outer, lifecycle: lifecycle.pop(),
            'mismatched run': lambda order, outer, lifecycle:
                order.update(run_id='different'),
            'mismatched attempt': lambda order, outer, lifecycle:
                outer[-1].update(attempt_id='worker-2'),
            'missing outer dispatch': lambda order, outer, lifecycle:
                outer.pop(1),
            'mismatched outer session': lambda order, outer, lifecycle:
                outer[-2].update(driver_session_id='other'),
            'mismatched task': lambda order, outer, lifecycle:
                lifecycle[3].update(task_id='other'),
            'mismatched session': lambda order, outer, lifecycle:
                lifecycle[2].update(driver_session_id='other'),
            'mismatched native event': lambda order, outer, lifecycle:
                lifecycle[-1].update(native_event_id='other'),
            'later recovery': lambda order, outer, lifecycle: lifecycle.append({
                'run_id': 'historical', 'task_id': 'worker', 'attempt_id': 'worker-1',
                'sequence': 5, 'event': 'recovery_intent'}),
            'later reused outer attempt': lambda order, outer, lifecycle: outer.extend([
                {'task_id': 'worker', 'event': 'running', 'attempt_id': 'worker-1',
                 'driver_session_id': 'session-2', 'driver_turn_id': 'turn-2'},
                {'task_id': 'worker', 'event': 'completion_unknown',
                 'attempt_id': 'worker-1', 'report_path': None,
                 'semantic_acceptance': 'not_decided_by_runner'},
            ]),
        }
        for name, mutate in cases.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp); self.legacy(root)
                run, order, outer, lifecycle = self.historical_max_turn_run(root)
                mutate(order, outer, lifecycle)
                (run / 'order.json').write_text(json.dumps(order))
                (run / 'events.jsonl').write_text(
                    ''.join(json.dumps(record) + '\n' for record in outer)
                )
                (run / 'lifecycle.jsonl').write_text(
                    ''.join(json.dumps(record) + '\n' for record in lifecycle)
                )
                before = self.snapshot(root)
                result = self.run_renderer(root)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn('active assignments', result.stderr)
                self.assertEqual(before, self.snapshot(root))

    def test_torn_native_failure_journal_keeps_assignment_active(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.legacy(root)
            run, _, _, _ = self.historical_max_turn_run(root)
            lifecycle = run / 'lifecycle.jsonl'
            lifecycle.write_bytes(lifecycle.read_bytes().rstrip(b'\n'))
            before = self.snapshot(root)
            result = self.run_renderer(root)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn('active assignments', result.stderr)
            self.assertEqual(before, self.snapshot(root))

    def test_retired_overrides_fail_explicitly(self):
        roles = renderer.validate_roles(renderer.load_json(Path(__file__).resolve().parents[1] / 'config/roles.json'))
        profiles = {'schema': 'implement-rfc.routing-profiles.v1', 'profiles': {'baseline': {}}}
        for name in renderer.RETIRED_ROLES:
            with self.assertRaisesRegex(ValueError, 'retired role selector'):
                renderer.select_routes(ROUTING, roles, profiles, explicit_routes={
                    'codex': {name: {'model': 'fixture', 'effort': 'low'}}})

    def test_independent_worker_and_review_overrides_both_providers(self):
        roles = renderer.validate_roles(renderer.load_json(Path(__file__).resolve().parents[1] / 'config/roles.json'))
        profiles = {'schema': 'implement-rfc.routing-profiles.v1', 'profiles': {'baseline': {}}}
        capabilities = {p: {'fixture': ['high', 'medium', 'low']} for p in ('codex', 'claude')}
        for provider in capabilities:
            for worker in ('sdd-worker', 'sdd-worker-deep'):
                routes, receipt = renderer.select_routes(ROUTING, roles, profiles, capabilities=capabilities,
                    order_routes={provider: {worker: {'model': 'fixture', 'effort': 'low'}}},
                    explicit_routes={provider: {'sdd-reviewer': {'model': 'fixture', 'effort': 'medium'}}})
                self.assertEqual(routes[provider][worker]['effort'], 'low')
                self.assertEqual(routes[provider]['sdd-reviewer']['effort'], 'medium')
                self.assertEqual(receipt['origins'][provider][worker], 'admitted_order')
                self.assertEqual(receipt['origins'][provider]['sdd-reviewer'], 'explicit_user')
                other = 'sdd-worker-deep' if worker == 'sdd-worker' else 'sdd-worker'
                self.assertEqual(routes[provider][other], ROUTING['providers'][provider]['classes'][ROUTING['assignments'][other]])
                self.assertIsNone(receipt['observed'])

    def test_clean_prior_snapshot_can_be_restored_with_hash_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); manifest_path = self.legacy(root)
            prior = json.loads(manifest_path.read_text())
            snapshot = {root / item['path']: (root / item['path']).read_text() for item in prior['files']}
            snapshot[manifest_path] = manifest_path.read_text()
            self.assertEqual(self.run_renderer(root).returncode, 0)
            renderer.publish_adapters(root, snapshot, manifest_path, prior, False)
            for path, content in snapshot.items():
                self.assertEqual(path.read_text(), content)
            self.assertFalse((root / '.codex/agents/sdd-integrator.toml').exists())
            self.assertFalse((root / '.codex/agents/sdd-worker-deep.toml').exists())
            self.assertFalse((root / '.codex/agents/sdd-reviewer-critical.toml').exists())
            self.assertEqual(self.run_renderer(root, '--check').returncode, 1)


class SchemaMigrationTests(unittest.TestCase):
    def test_narrow_v1_leaf_reader_and_extension_refusals(self):
        import copy
        original = renderer.load_json(Path(__file__).resolve().parents[1] / 'config/roles.json')
        legacy = json.loads(json.dumps(original).replace('sdd-', 'rfc-'))
        legacy['schema'] = 'implement-rfc.roles.v1'
        del legacy['roles']['rfc-integrator']
        del legacy['roles']['rfc-implementer']
        for role in legacy['roles'].values():
            del role['delegation']; role['may_spawn_utility'] = False
        roles = renderer.validate_roles(legacy)
        self.assertTrue(all(role['delegation'] == {'allowed_roles': []} for role in roles.values()))
        routing = json.loads(json.dumps(ROUTING).replace('sdd-', 'rfc-')); routing['schema'] = 'implement-rfc.routing.v1'
        del routing['assignments']['rfc-integrator']; del routing['session_routes']
        del routing['assignments']['rfc-implementer']
        for provider in routing['providers'].values():
            del provider['classes']['integration']
            del provider['classes']['implementation']
        renderer.validate_routing(routing, roles)
        bad = copy.deepcopy(legacy); bad['roles']['rfc-worker']['delegation'] = {'allowed_roles': ['rfc-utility']}
        with self.assertRaises(ValueError): renderer.validate_roles(bad)
        bad = copy.deepcopy(legacy); bad['roles']['rfc-worker']['may_spawn_utility'] = True
        with self.assertRaises(ValueError): renderer.validate_roles(bad)
        routing['session_routes'] = ROUTING['session_routes']
        with self.assertRaises(ValueError): renderer.validate_routing(routing, roles)
