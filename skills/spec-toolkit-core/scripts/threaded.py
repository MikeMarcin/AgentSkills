#!/usr/bin/env python3
"""One guarded coordinator step for the opt-in threaded recipe. Never retries a launch."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

import board_model as board
import execution_strategy as strategy
import board_shadow
import issue_board
import milestone_plan
import project_config
import workflow_preflight
from allocation import git

PLATFORM = {'darwin': 'mac', 'win32': 'win'}.get(sys.platform, 'linux')
SAFETY = 'safety-review'
HOLDS = {SAFETY, 'host-review'}
TERMINAL = {'done', 'blocked', 'human-pending'}
WORKER = """Work only in the new worktree on the specified branch at the exact base.
Read the repository rules, spec and assigned live card. The coordinator owns the claim.
Implement only this card within its named files and run its checks. Leave changes
unstaged. No commits, tracker edits, delegation, publication, permission or route
changes. Respect every approval and safety boundary. Stop on any restriction and
report safety-restricted. Never retry or restate denied work. Stop your commands
before returning. Return only one JSON object with id, dispatch, base (copy exactly),
state (ready, missing-input, missing-tool or safety-restricted), detail (evidence
or blocker), checks (map each successful check name to observed evidence), and
quiescent (boolean). Use missing-input or missing-tool only for ordinary non-policy
blockers. Never mark restricted work as an ordinary blocker.
"""


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def revision(root):
    return git(root, 'rev-parse', 'HEAD').stdout.strip()


def clean(root):
    require(not git(root, 'status', '--porcelain').stdout, 'preserve and reconcile checkout changes first')


def files(root, cfg, names):
    require(isinstance(names, list) and names, 'exact owned files required')
    for name in names:
        path = milestone_plan.safe_path(root, name)
        require(not any(c in name for c in '*?[\n\r')
                and not {'.git', '.mask'}.intersection(p.casefold() for p in Path(name).parts),
                'invalid owned path')
        protected = (cfg['issue_root'], cfg['rfc_root'], cfg['reservations_dir'], cfg['next_id']['path'])
        require(not any(path.is_relative_to(root / item) for item in protected), 'product files only')
    return set(names)


def binding(ctx, order, cid):
    root = ctx.source_root
    spec, base = order['spec'], order['base']
    require(re.fullmatch('[a-f0-9]{40}|[a-f0-9]{64}', base)
            and milestone_plan.safe_path(root, spec).is_file() and not any(c in spec for c in '*?[')
            and isinstance(order['change'], str) and order['change'].strip(), 'bind the approved spec change')
    git(root, 'merge-base', '--is-ancestor', base, 'HEAD')
    git(root, 'ls-files', '--error-unmatch', '--', spec)
    git(root, 'diff', '--quiet', base, 'HEAD', '--', spec)
    job = order['cards'][cid]
    files(root, ctx.config, job['paths'])
    checks = job['checks']
    require(set(job) == {'paths', 'checks'} and isinstance(checks, list) and checks
            and all(isinstance(k, str) and k.strip() for k in checks)
            and len(set(checks)) == len(checks), 'supply unique named acceptance checks')
    found = milestone_plan.discover(root, ctx.config, targets=[cid])
    if found['state'] == 'absent' and 'milestone' not in order:
        return None
    require(found['state'] == 'found' and order.get('milestone'), 'reconcile the adopted milestone')
    path = Path(found['path']).relative_to(root).as_posix()
    plan = milestone_plan.load_plan(Path(found['path']))
    milestone = next((m for m in plan['milestones'] if m['id'] == order['milestone']), None)
    accepted = set(order.get('accepted', []))
    require(milestone and not accepted - {m['id'] for m in plan['milestones']}
            and milestone['id'] not in accepted and set(milestone['depends_on']) <= accepted,
            'milestone not eligible')
    result = milestone_plan.resolve_binding(root, path, milestone['id'], [{'issue': cid}], ctx=ctx, plan=plan)
    require(result['references'] == 'resolved', 'unresolved milestone projection')
    return result


def queue(ctx, ids):
    require(ids and all(board.ID_RE.fullmatch(cid) for cid in ids), 'select exact card IDs')
    return issue_board.queue(ctx.source_root, ctx.config, [], PLATFORM, list(ids), False, history=True)


def plan(ctx, order, records):
    root = ctx.source_root
    require(isinstance(order['cards'], dict) and len(json.dumps(order)) <= 128 * 1024, 'bounded card order required')
    report = queue(ctx, order['cards'])
    pending = {cid: r['state'] for cid, r in records.items() if r['state'] not in TERMINAL}
    # A committed hold also survives a fresh checkout without the private receipts.
    cards, errors = board.read_cards(root, ctx.config)
    require(not errors, 'reconcile board errors')
    pending.update({cid: c.fields['blocked_by'] for cid, c in cards.items() if c.fields.get('blocked_by') in HOLDS})
    for row in report['cards']:
        cid = row['id']
        fields = cards[cid].fields
        row['eligible'] = (not pending and cid not in records and row['disposition'] == 'ready'
                           and not row['external_depends_on'] and not row['unmet_dependencies']
                           and not fields.get('owner') and not fields.get('closeout_for'))
        if row['eligible']:
            row['binding'] = binding(ctx, order, cid)
    return dict(pending=pending, cards=report['cards'])


def t3(root, *args, prompt=None):
    reply = subprocess.run(['t3', 'thread', *args, '--json'], input=prompt, text=True, cwd=root,
                           env=project_config.git_environment(), capture_output=True, timeout=90)
    require(reply.returncode == 0, 'host refused or outcome unknown. Stop for human review. Never redispatch.')
    return json.loads(reply.stdout, object_pairs_hook=strategy.unique_object)


def preflight(root, selected):
    program = workflow_preflight.program_command(None)
    require(program, 'MASK unavailable')
    report = workflow_preflight.preflight(root, program, selection=selected)
    require(report['state'] == 'ready', report['detail'])
    require(shutil.which('t3'), 'T3 unavailable')
    for command, flags in [('start', ['--worktree', '--branch', '--json']), ('show', ['--messages', '--json'])]:
        help_text = subprocess.run(['t3', 'thread', command, '--help'], capture_output=True, text=True,
                                   cwd=root, timeout=15, check=True).stdout
        require(all(flag in help_text for flag in flags), 'T3 thread capability unavailable')


def transition(ctx, cid, command, **extra):
    args = argparse.Namespace(command=command, id=cid, dry_run=False, platform=PLATFORM,
                              message=None, **extra)
    return issue_board.commit_transition(ctx.source_root, ctx.config, args)['commit']


def dispatch(ctx, args, records, save):
    root, cid = ctx.source_root, args.card
    require(args.launch_t3, 'dispatch requires explicit --launch-t3 authority')
    order = strategy.read_json(args.order)
    selected = strategy.validate_selection(strategy.read_json(args.selection))
    require(selected['topology_id'] == 'threaded' and set(selected['routing']) <= {'primary', 'worker'},
            'use the preserved threaded selection')
    clean(root)
    head = revision(root)
    report = plan(ctx, order, records)
    require(not report['pending'], 'reconcile the existing dispatch before starting another')
    row = next((r for r in report['cards'] if r['id'] == cid and r['eligible']), None)
    require(row, 'card outside eligible, unclaimed work')
    branch = git(root, 'branch', '--show-current').stdout.strip()
    require(branch, 'coordinator must be on a branch')
    preflight(root, selected)
    clean(root)
    require(git(root, 'branch', '--show-current').stdout.strip() == branch, 'coordinator branch changed')
    token = uuid.uuid4().hex
    record = dict(schema='implement-rfc.threaded.v1', id=cid, dispatch=token, root=str(root),
                  branch=branch, project=ctx.config['project'], selection=selected,
                  worker_branch='threaded/' + cid + '-' + token, order=order, binding=row['binding'],
                  state='claiming', before=head)
    save(record, create=True)  # No launch on an ambiguous claim or torn reply.
    record['base'] = transition(ctx, cid, 'claim', expect_revision=head)
    packet = {key: record[key] for key in ('id', 'dispatch', 'base', 'worker_branch', 'binding')}
    packet.update(spec=order['spec'], spec_base=order['base'], change=order['change'],
                  card=queue(ctx, [cid])['cards'][0]['path'], **order['cards'][cid])
    route = selected['routing'].get('worker')
    options = []
    if route:
        effort = 'reasoningEffort' if route['provider'] == 'codex' else 'effort'
        options = ['--provider', route['provider'], '--model', route['model'],
                   '--option', effort + '=' + route['effort']]
    live_claim(ctx, record)
    require(binding(ctx, order, cid) == record['binding'], 'binding changed during claim')
    record.update(state='launching', packet=packet)
    save(record)
    launch = t3(root, 'start', str(root), '-', '--worktree', record['base'], '--branch', record['worker_branch'],
                '--title', cid + ' ' + token, *options, prompt=WORKER + json.dumps(packet))
    require(all(isinstance(launch[k], str) and launch[k] for k in ('threadId', 'runId', 'projectId'))
            and not any(r.get('threadId') == launch['threadId'] for r in records.values()),
            'uncertain or reused host identity. Reconcile without relaunch.')
    record.update(state='running', threadId=launch['threadId'], runId=launch['runId'], projectId=launch['projectId'])
    return save(record)


def live_claim(ctx, record):
    root, cid = ctx.source_root, record['id']
    require(str(root) == record['root'] and ctx.config['project'] == record['project']
            and git(root, 'branch', '--show-current').stdout.strip() == record['branch']
            and revision(root) == record['base'], 'coordinator checkout, branch or claim revision changed')
    clean(root)
    row = queue(ctx, [cid])['cards'][0]
    require(row['disposition'] == 'in_progress' and not row['unmet_dependencies']
            and not row['external_depends_on'], 'claim changed')


def block(ctx, record, save, reason):
    root, cid = ctx.source_root, record['id']
    record.update(state=reason if reason in HOLDS else 'blocking', reason=reason)
    save(record)  # Latch the hold even if a concurrent edit prevents the board move.
    live_claim(ctx, record)
    lane = ctx.config['lanes']['blocked']
    with board_shadow.watch(root, ctx.config, 'move', cid, lane=lane, token=reason) as seen, issue_board.board_lock(root):
        changes, originals = issue_board.plan_move(root, ctx.config, cid, lane, None, reason)
        paths = sorted(p.relative_to(root).as_posix() for p in changes)
        issue_board.apply_changes(changes, originals)
        git(root, 'add', '--', *paths)
        git(root, 'commit', '--only', '-m', f'Block {cid} ({reason})', '--', *paths)
        seen.done('committed', commit=revision(root))
    record.update(state=reason if reason in HOLDS else 'blocked', commit=revision(root))
    return save(record)


def observe(ctx, record):
    reply = t3(ctx.source_root, 'show', record['threadId'], '--messages', '1')
    thread = reply['thread']
    require(all(thread[k] == record[k] for k in ('threadId', 'projectId'))
            and thread['latestRunId'] == record['runId'] and thread['parentThreadId'] is None
            and thread['relationshipToParent'] is None, 'unexpected thread lineage or run')
    if reply.get('error') or thread['status'] in ('cancelled', 'failed', 'interrupted', 'rolled_back'):
        return dict(state='host-review')
    if (thread['status'] != 'completed' or thread['activeRunId'] is not None or thread['pendingRequestCount']
            or thread.get('pendingBackgroundTasks') or thread.get('waitingForInput')):
        return None
    message = reply['messages'][-1]
    require(message['role'] == 'assistant' and message['runId'] == record['runId'], 'unbound response')
    report = json.loads(message['text'], object_pairs_hook=strategy.unique_object)
    if report.get('state') == 'safety-restricted' or report.get('safety_restricted'):
        return dict(state=SAFETY)
    require(set(report) == {'id', 'dispatch', 'base', 'state', 'checks', 'detail', 'quiescent'}
            and all(report[k] == record[k] for k in ('id', 'dispatch', 'base'))
            and report['quiescent'] is True and report['state'] in ('ready', 'missing-input', 'missing-tool')
            and isinstance(report['detail'], str) and report['detail'].strip(), 'ambiguous result. Human review required.')
    worker = Path(thread['worktreePath']).resolve()
    require(worker != ctx.source_root and worker.is_dir()
            and Path(git(worker, 'rev-parse', '--show-toplevel').stdout.strip()).resolve() == worker
            and Path(git(worker, 'rev-parse', '--path-format=absolute', '--git-common-dir').stdout.strip()).resolve()
            == ctx.source_common_dir and thread['branch'] == record['worker_branch']
            == git(worker, 'branch', '--show-current').stdout.strip(), 'worker worktree mismatch')
    route = record['selection']['routing'].get('worker')
    require(not route or (thread['providerInstanceId'], thread['model']) == (route['provider'], route['model']),
            'requested thread route mismatch')
    return dict(report=report, worktree=str(worker), provider=thread['providerInstanceId'], model=thread['model'])


def collect(ctx, record, save):
    require(record['state'] == 'running', 'no outstanding run to collect')
    observation = observe(ctx, record)
    if not observation:
        return record
    if observation.get('state') in HOLDS:
        return block(ctx, record, save, observation['state'])
    record.update(observation)
    live_claim(ctx, record)
    worker, report = Path(record['worktree']), record['report']
    require(revision(worker) == record['base'], 'worker moved its base')
    if report['state'] != 'ready':
        return block(ctx, record, save, report['state'])
    strategy.validate_selection(record['selection'])
    require(binding(ctx, record['order'], record['id']) == record['binding'], 'binding drift')
    checks = report['checks']
    require(isinstance(checks, dict) and set(checks) == set(record['packet']['checks'])
            and all(isinstance(v, str) and v.strip() for v in checks.values()), 'missing worker evidence')
    git(worker, 'diff', '--cached', '--quiet')
    changed = set(git(worker, 'ls-files', '-z', '--modified', '--others', '--exclude-standard').stdout.split('\0')) - {''}
    require(changed and changed <= files(worker, ctx.config, record['packet']['paths']),
            'empty or out-of-scope diff')
    paths = sorted(changed)
    record.update(state='recording', paths=paths)
    save(record)
    git(worker, 'add', '--', *paths)
    git(worker, 'commit', '--only', '-m', f"Candidate {record['id']} from thread {record['threadId']}", '--', *paths)
    candidate = revision(worker)
    clean(worker)
    require(git(worker, 'show', '-s', '--format=%P', candidate).stdout.strip() == record['base']
            and set(git(worker, 'diff', '--no-renames', '--name-only', '-z', record['base'], candidate).stdout.split('\0'))
            == changed | {''}, 'candidate differs from the reviewed scope')
    record.update(state='review', candidate=candidate)
    return save(record)


def integrate(ctx, record, save, acceptance):
    require(record['state'] == 'review', 'no candidate under review')
    observation = observe(ctx, record)
    if observation and observation.get('state') in HOLDS:
        return block(ctx, record, save, observation['state'])
    require(observation and all(record[k] == v for k, v in observation.items()), 'thread no longer settled at this result')
    live_claim(ctx, record)
    worker, cid, candidate = Path(record['worktree']), record['id'], record['candidate']
    clean(worker)
    require(revision(worker) == candidate, 'candidate changed')
    strategy.validate_selection(record['selection'])
    require(binding(ctx, record['order'], cid) == record['binding'], 'binding drift')
    require(acceptance.stat().st_size <= 128 * 1024, 'acceptance is too large')
    decision = strategy.read_json(acceptance)
    rows = decision['records']
    require({row['criterion'] for row in rows} == set(record['packet']['checks'])
            and len(rows) == len(record['packet']['checks']) and all(row['revision'] == candidate for row in rows),
            'supply coordinator evidence for each check on the exact candidate')
    for row in rows:
        row['evidence']['threaded'] = {key: record[key] for key in ('dispatch', 'threadId', 'runId', 'base')}
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'acceptance.json'
        path.write_text(json.dumps(decision), encoding='utf-8')
        preview = argparse.Namespace(command='finish', id=cid, dry_run=True, acceptance=path, expect_revision=candidate)
        issue_board.commit_transition(worker, ctx.config, preview)
        record.update(state='integrating', acceptance=decision)
        save(record)
        live_claim(ctx, record)
        git(ctx.source_root, 'merge', '--ff-only', '--no-overwrite-ignore', candidate)
        record['commit'] = transition(ctx, cid, 'finish', acceptance=path, expect_revision=candidate)
    record['state'] = decision['decision']
    return save(record)


def run(args):
    ctx = project_config.resolve_context(repo_root=args.repo_root)
    require(ctx.mode == 'project' and 'bookkeeping' in ctx.config, 'requires the selected Git project board. No tracker fallback.')
    folder = board.safe_path(ctx.source_common_dir, ctx.source_common_dir / 'implement-rfc-threaded')

    def load():
        return {path.stem: strategy.read_json(board.safe_path(folder, path)) for path in folder.glob('*.json')}

    def save(record, create=False):
        path = board.safe_path(folder, folder / (args.card + '.json'))
        issue_board.write_file(path, json.dumps(record, sort_keys=True).encode(), create=create, mode=0o600)
        return record

    if args.operation == 'plan':
        return plan(ctx, strategy.read_json(args.order), load())
    require(board.ID_RE.fullmatch(args.card), 'supply a board ID')
    folder.mkdir(mode=0o700, exist_ok=True)
    with issue_board.board_lock(ctx.source_root, folder):
        records = load()
        if args.operation == 'dispatch':
            return dispatch(ctx, args, records, save)
        record = records.get(args.card)
        require(record and record['id'] == args.card and record['root'] == str(ctx.source_root), 'no matching local assignment')
        if args.operation == 'safety-stop':
            require(record['state'] not in TERMINAL | HOLDS, 'no active assignment')
            return block(ctx, record, save, SAFETY)
        if args.operation == 'collect':
            return collect(ctx, record, save)
        return integrate(ctx, record, save, args.acceptance)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo-root', type=Path, required=True)
    commands = parser.add_subparsers(dest='operation', required=True)
    for name in ('plan', 'dispatch', 'collect', 'integrate', 'safety-stop'):
        command = commands.add_parser(name)
        command.add_argument('--json', action='store_true', help='always emitted')
        if name in ('plan', 'dispatch'):
            command.add_argument('--order', type=Path, required=True)
        if name != 'plan':
            command.add_argument('--card', required=True)
        if name == 'dispatch':
            command.add_argument('--selection', type=Path, required=True)
            command.add_argument('--launch-t3', action='store_true')
        if name == 'integrate':
            command.add_argument('--acceptance', type=Path, required=True)
    try:
        result = run(parser.parse_args())
        print(json.dumps(result))
        return 1 if result.get('state') in HOLDS else 0
    except (ValueError, OSError, TypeError, KeyError, IndexError, AttributeError, subprocess.SubprocessError) as exc:
        print(json.dumps(dict(state='reconcile', detail=str(exc))))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
