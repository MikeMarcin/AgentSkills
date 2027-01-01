"""Board state in Git: real clones, one bare remote, the real board commands. No network."""
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from test_board_service import ROOT, SCRIPTS, STATUSES, Case

sys.path.insert(0, str(ROOT / "skills/spec-toolkit-core/tests"))
import board_git  # noqa: E402
import board_model  # noqa: E402
from board_service.store import Store  # noqa: E402
from project_fixtures import CONFIG, git, init_repo  # noqa: E402

LANES = {status: lane for lane, status in CONFIG["lane_statuses"].items()}
RFC = "RFC-APP-0001"
CARDS = {  # id: (status, rfcs, depends_on)
    "APP-0001": ("Done", [], []), "APP-0002": ("Ready", [], ["APP-0001"]), "APP-0003": ("Ready", [RFC], []),
    "APP-0004": ("In Progress", [], []), "APP-0005": ("Backlog", [RFC], ["APP-0003"]), "APP-0006": ("Ready", [], [])}
SECRET = "Unannounced product name"


def card_text(card, status, rfcs, deps):
    return (f'---\nschema: "implement-rfc.card.v1"\nid: "{card}"\ntitle: "{SECRET}"\nstatus: "{status}"\n'
            f'rfcs: {json.dumps(rfcs)}\ndepends_on: {json.dumps(deps)}\n---\n\n# {SECRET}\n\n'
            f'[Two](../{LANES[CARDS["APP-0002"][0]]}/APP-0002-card.md)\n')


class GitCase(Case):
    def setUp(self):
        self.repos = {}
        super().setUp()

    def seed(self):
        """Called by Case.setUp once the service is up."""
        self.remote = self.base / "fixture.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", self.remote], check=True)
        # Like GitHub, this remote accepts a forced push. The tests must notice one themselves.
        git(self.remote, "config", "core.logAllRefUpdates", "always")
        first = self.base / "clone-m5"
        init_repo(first, auto_maintenance=False)
        issues = first / "docs/issues"
        for card, (status, rfcs, deps) in CARDS.items():
            path = issues / LANES[status] / f"{card}-card.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(card_text(card, status, rfcs, deps))
        (issues / "NEXT_ID").write_text("APP-0007\n")
        (first / "docs/rfcs").mkdir()
        (first / f"docs/rfcs/{RFC}-plan.md").write_text(f'---\nid: "{RFC}"\nstatus: "Implementing"\n---\n\n[Six](../issues/20-ready/APP-0006-card.md)\n')
        context = first / ".mask/skill-config/implement-rfc/project.json"
        config = json.loads(context.read_text())
        config["bookkeeping"] = dict(deferring_lanes=["00-inbox", "10-backlog", "50-blocked"], parked_on=["human-review"],
                                     blocked_by_forbidden_prefixes=[], link_roots=["docs"], protected_globs=[], editable_globs=[])
        context.write_text(json.dumps(config))
        self.config = config
        git(first, "add", ".")
        git(first, "commit", "-qm", "Board")
        git(first, "remote", "add", "origin", str(self.remote))
        git(first, "push", "-q", "-u", "origin", "main")
        self.repos["m5"] = first
        for name in ("m4", "win"):
            self.clone(name)
        self.client("m5").seed(self.baseline(first))

    def clone(self, name):
        path = self.base / ("clone-" + name)
        subprocess.run(["git", "clone", "-q", str(self.remote), str(path)], check=True)
        for key, value in (("user.name", name), ("user.email", name + "@example.invalid"), ("maintenance.auto", "false")):
            git(path, "config", key, value)
        self.repos[name] = path
        return path

    def baseline(self, root):
        return dict(commit=git(root, "rev-parse", "HEAD"), next={"APP": 7}, deferring=STATUSES,
                    items=[dict(id=i, status=s) for i, (s, _, _) in CARDS.items()])

    def board(self, machine, **kw):
        client = self.client(machine, **kw) if (self.token(machine)).exists() else None
        return board_git.Board(board_git.Repo(self.repos[machine]), self.config, client)

    def cli(self, script, *args, cwd=None, fail=False):
        result = subprocess.run([sys.executable, "-B", SCRIPTS / script, *map(str, args)], cwd=cwd, capture_output=True, text=True)
        self.assertEqual(bool(result.returncode), fail, result.stdout + result.stderr)
        return result.stdout

    def act(self, machine, action, card, push=True, session="s1"):
        """What a board hook will do: ask, run the real command, report."""
        root, client = self.repos[machine], self.client(machine, session)
        deps = CARDS[card][2]
        fields = {"claim": {"from": "Ready"}, "finish": {"from": "In Progress", "to": "Done"}}[action]
        handle = client.ask(action, git(root, "rev-parse", "HEAD"), id=card, deps=deps, **fields)
        extra = []
        if action == "finish":
            decision = self.base / "decision.json"
            decision.write_text(json.dumps(dict(approved=True, decision="done", records=[
                dict(criterion="works", outcome="pass", revision="r", evidence=dict(kind="command", detail="test"))])))
            extra = ["--acceptance", decision]
        self.cli("issue_board.py", "--repo-root", root, action, card, *extra)
        commit = git(root, "rev-parse", "HEAD")
        result = client.report(handle, "committed", commit=commit)
        if push:
            git(root, "push", "-q", "origin", "main")
        return result

    def pull(self, machine):
        git(self.repos[machine], "pull", "-q", "--rebase", "origin", "main")

    def tip(self, branch="main"):
        return git(self.remote, "rev-parse", "--verify", branch)

    def on_main(self):
        cards = board_git.Board(board_git.Repo(self.remote), self.config).cards("main")
        return {i: m.values["status"] for i, (_, _, m) in cards.items()}

    def assert_linear(self, branch):
        """Every value the remote branch ever had is still in its history."""
        for commit in git(self.remote, "log", "-g", "--format=%H", branch).split():
            git(self.remote, "merge-base", "--is-ancestor", commit, branch)


class Saving(GitCase):
    def test_two_machines_saving_the_same_operations_make_one_commit(self):
        """RFC-ASK-0036-AC09."""
        script = ("import sys,time,json;sys.path[:0]=[sys.argv[1],sys.argv[2]];import board_git as g,board_client as c;"
                  "b=g.Board(g.Repo(sys.argv[3]),json.load(open(sys.argv[4])),c.BoardClient(sys.argv[5],open(sys.argv[6]).read(),"
                  "'demo',sys.argv[7],'t','s'));time.sleep(max(0,float(sys.argv[8])-time.time()));print(json.dumps(b.save()))")
        for turn in range(4):
            for n in range(3):
                client = self.client("win", f"t{turn}-{n}")
                asked = client.ask("reserve", "a" * 40, area="APP", count=1)
                client.report(asked, "failed", reason="test")
            start = time.time() + 1
            jobs = [subprocess.Popen(
                [sys.executable, "-B", "-c", script, SCRIPTS, ROOT, self.repos[m],
                 self.repos[m] / ".mask/skill-config/implement-rfc/project.json", self.url, self.token(m),
                 self.base / ("state-" + m), str(start)], stdout=subprocess.PIPE, text=True) for m in ("m5", "m4", "win")]
            results = [json.loads(j.communicate(timeout=60)[0]) for j in jobs]
            self.assertEqual(len({r["commit"] for r in results}), 1)
            self.assertEqual(self.tip("board-state"), results[0]["commit"])
        self.assertEqual(int(git(self.remote, "rev-list", "--count", "board-state")), results[0]["seq"])
        self.assertEqual(git(self.remote, "rev-list", "--merges", "board-state"), "")
        self.assert_linear("board-state")

    def test_the_next_action_elsewhere_saves_what_a_stopped_machine_left(self):
        """RFC-ASK-0036-AC09."""
        self.act("m5", "claim", "APP-0002")
        left = self.store.totals("m5", "demo")
        self.pull("m4")
        self.act("m4", "claim", "APP-0006")
        saved = self.board("m4").save()
        self.assertEqual(saved["saved"], 5)
        self.assertGreaterEqual(left["unsaved"]["seconds"], 0)
        entries = self.board("win").log(saved["commit"]) if self.board("win").refresh() else None
        self.assertEqual([e["entry"]["kind"] for e in entries], ["seed", "ask", "report", "ask", "report"])
        self.assertEqual(self.board("m5").save()["saved"], 0)

    def test_nothing_local_is_touched_and_unpushed_work_stays_local(self):
        root = self.repos["m5"]
        self.act("m5", "claim", "APP-0002", push=False)
        (root / "docs/issues/NEXT_ID").write_text("APP-0050\n")
        (root / "staged.txt").write_text("staged")
        git(root, "add", "staged.txt")
        self.pull("m4")
        (self.repos["m4"] / "other.txt").write_text("x")
        git(self.repos["m4"], "add", ".")
        git(self.repos["m4"], "commit", "-qm", "Other")
        git(self.repos["m4"], "push", "-q", "origin", "main")

        def local():
            return (git(root, "status", "--porcelain"), git(root, "diff", "--cached"), git(root, "symbolic-ref", "HEAD"),
                    git(root, "for-each-ref", "refs/heads", "refs/remotes", "refs/tags"), git(root, "stash", "list"))
        before, commit = local(), git(root, "rev-parse", "HEAD")
        tool = self.board("m5")
        saved = tool.save()
        result = tool.checkpoint(saved["commit"], push=True)
        self.assertEqual(result["unmerged"], [dict(id="APP-0002", commit=commit, branch=None)])
        self.assertEqual(local(), before)
        self.assertNotIn("new-", git(root, "for-each-ref", "refs/board"))
        self.assertNotEqual(subprocess.run(["git", "-C", self.remote, "cat-file", "-e", commit], capture_output=True).returncode, 0)

    def test_deleted_or_edited_branch_is_put_back_without_force(self):
        tool = self.board("m5")
        self.act("m5", "claim", "APP-0002")
        good = tool.save()["commit"]
        git(self.remote, "update-ref", "-d", "refs/heads/board-state")
        self.assertEqual(tool.save()["commit"], good)
        root = self.repos["m4"]
        git(root, "fetch", "-q", "origin", "board-state")
        git(root, "switch", "-q", "-c", "edit", "FETCH_HEAD")
        (root / "cards/APP/APP-0002.json").write_text("{}")
        (root / "stray.txt").write_text("x")
        git(root, "add", ".")
        git(root, "commit", "-qm", "Tidy")
        git(root, "push", "-q", "origin", "edit:board-state")
        fixed = tool.save()
        self.assertTrue(fixed["repaired"])
        self.assertEqual(git(self.remote, "rev-parse", good + "^{tree}"), git(self.remote, "rev-parse", "board-state^{tree}"))
        self.assertEqual(tool.save()["saved"], 0)
        self.act("m5", "finish", "APP-0002")
        self.assertEqual(tool.save()["saved"], 2)
        self.assert_linear("board-state")

    def test_a_service_restored_from_an_old_copy_cannot_overwrite_git(self):
        self.stop()
        shutil.copytree(self.data, self.base / "old")
        self.start()
        tool = self.board("m5")
        self.act("m5", "claim", "APP-0002")
        tip = tool.save()["commit"]
        self.stop()
        shutil.rmtree(self.data)
        shutil.copytree(self.base / "old", self.data)
        self.data.chmod(0o700)
        self.start()
        with self.assertRaisesRegex(board_git.Problem, "behind Git"):
            self.board("m5").save()
        for session in ("a", "b", "c"):
            self.client("m4", session).ask("reserve", "a" * 40, area="APP", count=1)
        with self.assertRaisesRegex(board_git.Problem, "different histories"):
            self.board("m5").save()
        self.assertEqual(self.tip("board-state"), tip)

    def test_pushed_bytes_hold_no_names_or_text_and_start_no_ci(self):
        self.enroll("kitchen-laptop", "demo")
        self.repos["kitchen-laptop"] = self.repos["m4"]
        os.makedirs(self.repos["m5"] / ".github/workflows")
        (self.repos["m5"] / ".github/workflows/ci.yml").write_text("on: push\n")
        git(self.repos["m5"], "add", ".")
        git(self.repos["m5"], "commit", "-qm", "CI")
        git(self.repos["m5"], "push", "-q", "origin", "main")
        self.pull("m4")
        client = self.client("kitchen-laptop", "alice-session")
        client.worktree = "alice-secret-tree"
        asked = client.ask("claim", "a" * 40, id="APP-0002", deps=[], **{"from": "Ready"})
        client.report(asked, "committed", commit=git(self.repos["m4"], "rev-parse", "HEAD"))
        tool = self.board("kitchen-laptop")
        saved = tool.save()
        tool.checkpoint(saved["commit"], push=True)
        seen = b""
        for commit in git(self.remote, "rev-list", "board-state").split():
            seen += subprocess.run(["git", "-C", self.remote, "cat-file", "commit", commit], capture_output=True, check=True).stdout
            names = git(self.remote, "ls-tree", "-r", "--name-only", commit).splitlines()
            self.assertFalse([n for n in names if not n.startswith(("cards/", "log/")) and n not in ("board.json", "README.md")])
            seen += b"".join(subprocess.run(["git", "-C", self.remote, "show", f"{commit}:{n}"], capture_output=True,
                                            check=True).stdout for n in names)
        seen += subprocess.run(["git", "-C", self.remote, "show", "main:docs/issues/board-checkpoint.json"],
                               capture_output=True, check=True).stdout
        self.assertIn(b'"decision":"granted"', seen)
        names = {name: alias for alias, name in json.loads(self.admin("aliases").stdout).items()}
        self.assertIn(names["kitchen-laptop"].encode(), seen)
        for secret in ("kitchen", "laptop", "alice", SECRET, "Unannounced", client.session, str(self.base), "m5"):
            self.assertNotIn(secret.encode(), seen)
        self.assertNotEqual(subprocess.run(["git", "-C", self.remote, "merge-base", "main", "board-state"],
                                           capture_output=True).returncode, 0)

    def test_operations_waiting_longer_than_fifteen_minutes_raise_a_warning(self):
        now = [time.time()]
        store = Store(self.data / "board.sqlite", clock=lambda: now[0])
        self.assertFalse(store.totals("m5", "demo")["unsaved"]["warning"])
        now[0] += 16 * 60
        self.assertTrue(store.totals("m5", "demo")["unsaved"]["warning"])
        self.board("m5").save()
        self.assertEqual(store.totals("m5", "demo")["unsaved"], dict(seconds=0, warning=False))
        # A branch that disappears must bring the warning back.
        git(self.remote, "update-ref", "-d", "refs/heads/board-state")
        tool = self.board("m5")
        tool.note(board_git.State())
        self.assertTrue(store.totals("m5", "demo")["unsaved"]["warning"])


    @unittest.skipUnless(os.name == "posix", "a shell script stands in for Git")
    def test_a_stuck_git_is_given_up_with_everything_it_started(self):
        fake = self.base / "fake/git"
        fake.parent.mkdir()
        fake.write_text("#!/bin/sh\nsleep 40 &\nsleep 40\n")
        fake.chmod(0o755)
        began = time.monotonic()
        with mock.patch.dict(os.environ, PATH=f"{fake.parent}:{os.environ['PATH']}"), self.assertRaises(subprocess.TimeoutExpired):
            board_git.Repo(self.repos["m5"]).run("push", timeout=0.5)
        self.assertLess(time.monotonic() - began, 15)


class Checkpoints(GitCase):
    def checkpoint(self, commit="main"):
        return json.loads(git(self.remote, "show", f"{commit}:docs/issues/board-checkpoint.json"))

    def test_a_landing_carries_its_own_checkpoint(self):
        """RFC-ASK-0036-AC09."""
        self.act("m5", "claim", "APP-0002")
        pushes = len(git(self.remote, "log", "-g", "--format=%H", "main").split())
        root = self.repos["m5"]
        (root / "feature.txt").write_text("feature")
        git(root, "add", ".")
        git(root, "commit", "-qm", "Feature")
        self.act("m5", "finish", "APP-0002", push=False)
        work = git(root, "rev-parse", "HEAD")
        dry = self.board("m5").land("HEAD")
        self.assertEqual((dry["landed"], dry["pushed"]), (["APP-0002"], False))
        self.assertEqual(len(git(self.remote, "log", "-g", "--format=%H", "main").split()), pushes)
        result = self.board("m5").land("HEAD", push=True)
        self.assertEqual(result["commit"], dry["commit"], "the same facts make the same commit")
        self.assertEqual(len(git(self.remote, "log", "-g", "--format=%H", "main").split()), pushes + 1)
        self.assertEqual(git(self.remote, "rev-parse", "main^"), work)
        saved = self.checkpoint()
        self.assertEqual((saved["base"], saved["state_commit"]), (work, self.tip("board-state")))
        item = {i["id"]: i for i in saved["items"]}["APP-0002"]
        self.assertEqual((item["status"], item["landing"]), ("Done", work))
        self.assertEqual(self.board("m5").check(saved, work), [])

    def test_a_card_of_a_larger_rfc_is_not_a_landing_but_the_rfc_is(self):
        root = self.repos["m5"]
        self.act("m5", "claim", "APP-0003")
        self.act("m5", "finish", "APP-0003", push=False)
        result = self.board("m5").land("HEAD", push=True)
        self.assertEqual((result["landed"], result["checkpoint"], self.tip()), ([], None, git(root, "rev-parse", "HEAD")))
        path = root / f"docs/rfcs/{RFC}-plan.md"
        path.write_text(path.read_text().replace("Implementing", "Auto-Verified"))
        git(root, "commit", "-qam", "Close the RFC")
        self.assertEqual(self.board("m5").land("HEAD", push=True)["landed"], [RFC])
        self.assertEqual(self.checkpoint()["base"], git(root, "rev-parse", "HEAD"))

    def push_code(self, name):
        root = self.repos["win"]
        (root / name).write_text("x")
        git(root, "add", ".")
        git(root, "commit", "-qm", name)
        while subprocess.run(["git", "-C", root, "push", "-q", "origin", "main"], capture_output=True).returncode:
            git(root, "pull", "-q", "--rebase", "origin", "main")

    def assert_nothing_lost(self, names, checkpoints):
        self.assertEqual(git(self.remote, "log", "--format=%s", "main").count("Board checkpoint"), checkpoints)
        self.assertLessEqual(set(names), set(git(self.remote, "ls-tree", "--name-only", "main").split()))
        self.assert_linear("main")

    def test_main_moving_between_the_check_and_the_push_means_a_new_check(self):
        """RFC-ASK-0036-AC09. Every checkpoint loses twice at the worst moment."""
        tool, names, results = self.board("m4"), [], []
        real = tool.repo.push

        def push(made, branch, before):
            if branch == "main" and len(results) % 3 != 2:
                names.append(f"late-{len(names)}.txt")
                self.push_code(names[-1])
            done = real(made, branch, before)
            if branch == "main":
                results.append(done)
            return done
        tool.repo.push = push
        for n in range(3):
            client = self.client("m4", f"n{n}")
            client.report(client.ask("reserve", "a" * 40, area="APP", count=1), "failed", reason="test")
            tool.checkpoint(tool.save()["commit"], push=True, requested=True)
            saved = self.checkpoint()
            self.assertEqual(saved["base"], git(self.remote, "rev-parse", "main^"))
            self.assertEqual(tool.check(saved, saved["base"]), [])
        self.assertEqual(results, [False, False, True] * 3)
        self.assert_nothing_lost(names, 3)

    def test_checkpoints_land_while_another_machine_pushes(self):
        """RFC-ASK-0036-AC09. A live race, paced by how fast this computer is right now."""
        tool, names, failures, stop = self.board("m4"), [], [], threading.Event()
        state = tool.save()["commit"]
        began = time.monotonic()
        tool.checkpoint(state, push=True)
        pace, pause = time.monotonic() - began, random.Random(7)

        def busy():
            try:
                while not stop.is_set():
                    self.push_code(f"code-{len(names)}.txt")
                    names.append(f"code-{len(names)}.txt")
                    stop.wait(pause.uniform(0, 5 * pace))
            except Exception as error:
                failures.append(error)
        worker = threading.Thread(target=busy)
        worker.start()
        try:
            for n in range(5):
                client = self.client("m4", f"n{n}")
                client.report(client.ask("reserve", "a" * 40, area="APP", count=1), "failed", reason="test")
                tool.checkpoint(tool.save()["commit"], push=True, requested=True)
        finally:
            stop.set()
            worker.join(60)
        self.assertEqual(failures, [])
        self.assertGreater(len(names), 1)
        self.assert_nothing_lost(names, 6)

    def test_missing_cards_and_landings_are_refused(self):
        """RFC-ASK-0036-AC09."""
        tool = self.board("m5")
        first = tool.checkpoint(tool.save()["commit"], push=True)
        good = self.checkpoint()
        # A card finished on this machine only.
        self.act("m5", "claim", "APP-0002", push=False)
        self.act("m5", "finish", "APP-0002", push=False)
        state = tool.save()["commit"]
        with self.assertRaises(board_git.Problem) as caught:
            tool.checkpoint(state, push=True, requested=True)
        self.assertEqual(caught.exception.details, ["APP-0002: card on main is different", "APP-0002: landing missing from main"])
        self.assertEqual(self.tip(), first["commit"])
        self.assertTrue(json.loads((tool.client.state / "checkpoint.json").read_text())["problems"])
        # On a pushed branch it is listed there, not called landed.
        git(self.repos["m5"], "push", "-q", "origin", "main:refs/heads/topic")
        result = tool.checkpoint(state, push=True, requested=True)
        self.assertEqual([(u["id"], u["branch"]) for u in result["unmerged"]], [("APP-0002", "topic")])
        # A squash merge replaces the reported commit, so main's own commit is cited.
        self.pull("m5")
        squashed = git(self.repos["m5"], "rev-parse", "HEAD")
        git(self.repos["m5"], "push", "-q", "origin", "main")
        tool.checkpoint(state, push=True, requested=True)
        for change, expected in (
                (dict(content="0" * 40), "different"), (dict(landing="0" * 40), "landing missing"), (dict(id="APP-0099"), "card missing")):
            bad = json.loads(json.dumps(good))
            next(i for i in bad["items"] if i["status"] == "Done").update(change)
            self.assertIn(expected, " ".join(tool.check(bad, good["base"])))
        self.assertEqual(tool.check(good, good["base"]), [])
        self.assertTrue(tool.check(dict(good, seq=99), good["base"]))
        self.assertTrue(squashed)

    def test_a_refused_checkpoint_does_not_hold_back_the_work(self):
        self.act("m5", "claim", "APP-0002", push=False)
        self.act("m5", "finish", "APP-0002", push=False)
        self.board("m5").save()
        self.act("m4", "claim", "APP-0006", push=False)
        self.act("m4", "finish", "APP-0006", push=False)
        result = self.board("m4").land("HEAD", push=True)
        self.assertIn("APP-0002: landing missing from main", result["details"])
        self.assertEqual(self.tip(), git(self.repos["m4"], "rev-parse", "HEAD"))

    def test_when_a_checkpoint_is_due(self):
        tool = self.board("m5")
        state = tool.save()["commit"]
        self.assertEqual(tool.checkpoint(state)["reason"], "first")
        self.assertEqual(self.tip(), git(self.repos["m5"], "rev-parse", "HEAD"), "shadow mode only checks")
        self.assertEqual(tool.checkpoint(state)["result"], "not-due")
        self.act("m5", "claim", "APP-0006")
        state = tool.save()["commit"]
        self.assertEqual(tool.checkpoint(state)["result"], "not-due")
        self.assertEqual(tool.checkpoint(state, requested=True)["reason"], "requested")
        self.act("m5", "finish", "APP-0006")
        self.assertEqual(tool.checkpoint(tool.save()["commit"])["reason"], "landing")
        now = [time.time() + 86400]
        store = Store(self.data / "board.sqlite", clock=lambda: now[0])
        store.ask("m5", "demo", dict(key="1" * 32, action="reserve", area="APP", count=1, base="a" * 40, session="s", worktree="t"))
        self.assertEqual(tool.checkpoint(tool.save()["commit"])["reason"], "daily")


class Rebuilding(GitCase):
    def work(self):
        """Some saved work, a checkpoint, then more that never reached Git's record."""
        self.act("m5", "claim", "APP-0002")
        self.act("m5", "finish", "APP-0002")
        self.pull("m4")
        tool = self.board("m4")
        tool.checkpoint(tool.save()["commit"], push=True)
        self.pull("m4")
        self.act("m4", "claim", "APP-0006")
        self.board("m4").save()
        self.pull("m5")
        self.act("m5", "claim", "APP-0003")
        self.promised = self.client("m5").ask("reserve", "a" * 40, area="APP", count=2)["answer"]["ids"]

    def acknowledged(self):
        keys = set()
        for machine in ("m5", "m4", "win"):
            for held in self.client(machine).kept().values():
                for item in held:
                    body = item["entry"]["body"]
                    keys |= {b["key"] for b in (body.get("ask"), body.get("report")) if b}
        return keys

    def rebuild(self, source):
        """On a machine that has never seen the project, with a new service and new tokens."""
        self.stop()
        shutil.rmtree(self.data)
        self.repos["spare"] = self.clone(f"spare-{source}-{len(self.repos)}")
        dump = self.base / (source + ".json")
        dump.unlink(missing_ok=True)
        self.cli("board_git.py", "--repo-root", self.repos["spare"], "dump", "--source", source, "--output", dump)
        self.data = Path(tempfile.mkdtemp(dir=self.base, prefix="data-"))
        self.data.chmod(0o700)
        self.admin("restore", dump)
        self.store = Store(self.data / "board.sqlite")
        for machine in ("m5", "m4", "win"):
            self.enroll(machine, "demo")
        self.start()
        self.assertEqual(self.code(self.client("m5"), "ask", dict(
            key="2" * 32, action="reserve", area="APP", count=1, base="a" * 40, session="s", worktree="t")), 503)
        for machine in ("m5", "m4", "win"):
            self.assertEqual(self.client(machine).recover()["contradicted"], 0)
        return json.loads(self.admin("finish-restore", "demo").stdout)

    def check(self, keys, claimed=("APP-0003", "APP-0006")):
        for key in keys:
            self.store.operation("m4", "demo", key)
        known = self.client("m5").send("items?" + "&".join("id=" + i for i in CARDS))["items"]
        self.assertEqual({i: k["status"] for i, k in known.items()}, self.on_main())
        self.assertEqual([i for i, k in known.items() if k["owner"]], [])
        finish = {"from": "In Progress", "to": "Done"}
        old = self.client("m4", "after").ask("finish", "a" * 40, id="APP-0006", deps=[], **finish)
        self.assertEqual(old["answer"]["reason"], "old-epoch")
        fresh = self.client("win").ask("reserve", "a" * 40, area="APP", count=1)["answer"]["ids"]
        self.assertGreater(fresh[0], max(self.promised))
        # Reissue the claim, then the same finish is accepted.
        again = self.client("m4").ask("move", "a" * 40, id="APP-0006", deps=[], to="In Progress", **{"from": "In Progress"})
        result = self.client("m4").report(again, "committed", commit=git(self.repos["m4"], "rev-parse", "HEAD"))
        self.assertEqual((result["result"], result["current"]["owner"]["machine"]), ("agree", "m4"))
        self.assertEqual(self.client("m4").ask("finish", "a" * 40, id="APP-0006", deps=[], **finish)["answer"]["decision"], "granted")

    def test_from_board_state_and_receipts(self):
        """RFC-ASK-0036-AC07, first part."""
        self.work()
        keys = self.acknowledged()
        self.assertGreaterEqual(len(keys), 4)
        result = self.rebuild("board-state")
        self.assertEqual((result["gaps"], result["recovered"], result["claims_ended"]), ([], 3, 2))
        self.check(keys)
        # The rebuilt service carries on from what Git already holds.
        self.assertGreater(self.board("m5").save()["saved"], 3)
        self.assert_linear("board-state")

    def test_from_a_checkpoint_and_receipts(self):
        """RFC-ASK-0036-AC07, second part."""
        self.work()
        keys = self.acknowledged()
        git(self.remote, "update-ref", "-d", "refs/heads/board-state")
        result = self.rebuild("checkpoint")
        self.assertEqual((result["gaps"], result["recovered"], result["claims_ended"]), ([], 5, 2))
        covered = json.loads(git(self.remote, "show", "main:docs/issues/board-checkpoint.json"))["seq"]
        later = {b["key"] for m in ("m5", "m4") for held in self.client(m).kept().values() for e in held
                 if e["entry"]["seq"] > covered for b in (e["entry"]["body"].get("ask"), e["entry"]["body"].get("report")) if b}
        self.assertTrue(later)
        self.check(later & keys)
        saved = self.board("m5").save()
        self.board("m5").checkpoint(saved["commit"], push=True, requested=True)
        # The branch now starts at the checkpoint, and can itself be rebuilt from.
        self.assertEqual(self.rebuild("board-state")["gaps"], [])

    def test_a_second_loss_right_after_a_rebuild(self):
        """The rebuild makes entries of its own. Someone besides the new service must hold them."""
        self.work()
        self.assertEqual(self.rebuild("board-state")["gaps"], [])
        self.client("win").ask("reserve", "a" * 40, area="APP", count=1)
        self.assertEqual(self.rebuild("board-state")["gaps"], [])

    def test_receipts_go_only_when_git_covers_them(self):
        self.act("m5", "claim", "APP-0002")
        tool = self.board("m5")
        kept = len(tool.client.kept())
        self.assertEqual(kept, 2)
        commit = tool.save()["commit"]
        tool.checkpoint(commit)
        self.assertEqual(len(tool.client.kept()), kept, "a check that pushes nothing covers nothing")
        self.act("m5", "claim", "APP-0006")
        tool.checkpoint(commit, push=True)
        self.assertEqual([p.parent.name for p in tool.client.kept()], ["receipts"])

    def test_missing_operations_are_named_and_need_a_decision(self):
        self.board("m5").save()
        self.act("m5", "claim", "APP-0002")
        self.pull("m4")
        self.act("m4", "claim", "APP-0006")
        shutil.rmtree(self.client("m5").state)
        with self.assertRaises(AssertionError) as caught:
            self.rebuild("board-state")
        self.assertIn("3", str(caught.exception))
        done = json.loads(self.admin("finish-restore", "demo", "--accept-gaps").stdout)
        self.assertEqual((done["gaps"], done["recovered"]), ([2, 3], 2))
        self.board("m4").save()

    def test_a_damaged_dump_is_refused(self):
        self.act("m5", "claim", "APP-0002")
        self.board("m5").save()
        dump = self.board("m5").dump("board-state")
        dump["entries"][1]["entry"]["body"]["ask"]["id"] = "APP-0003"
        other = Store(self.base / "other.sqlite")
        with self.assertRaisesRegex(ValueError, "damaged at operation 2"):
            other.restore(dump)

    def test_backup_restores_by_copying(self):
        self.act("m5", "claim", "APP-0002")
        self.admin("backup", self.base / "copy.sqlite")
        self.admin("backup", self.base / "copy.sqlite", fail=True)
        copy = Store(self.base / "copy.sqlite")
        self.assertEqual(copy.items("m5", "demo", ["APP-0002"]), self.store.items("m5", "demo", ["APP-0002"]))


class WithoutTheService(GitCase):
    def test_status_and_age_offline(self):
        """RFC-ASK-0036-AC08."""
        self.act("m5", "claim", "APP-0002")
        self.board("m5").save()
        self.stop()
        value = json.loads(self.cli("board_git.py", "--repo-root", self.repos["win"], "status"))
        self.assertEqual({c["id"]: c["status"] for c in value["cards"]}, self.on_main())
        self.assertTrue(all(0 <= c["age_seconds"] < 120 for c in value["cards"]))
        self.remote.rename(self.base / "gone.git")
        tool = board_git.Board(board_git.Repo(self.repos["win"]), self.config)
        later = tool.status(now=time.time() + 3600)
        self.assertEqual((later["online"], later["source"]), (False, "board-state"))
        self.assertGreaterEqual(later["age_seconds"], 3600)
        self.assertEqual(len(later["cards"]), len(CARDS))

    def test_status_from_the_checkpoint_when_board_state_is_gone(self):
        tool = self.board("m5")
        tool.checkpoint(tool.save()["commit"], push=True)
        git(self.remote, "update-ref", "-d", "refs/heads/board-state")
        self.stop()
        value = board_git.Board(board_git.Repo(self.clone("new")), self.config).status()
        self.assertEqual((value["source"], len(value["cards"])), ("checkpoint", len(CARDS)))

    def test_export_is_a_valid_board_that_the_board_commands_accept(self):
        """RFC-ASK-0036-AC08. After a switch the folders are out of date and the service is right."""
        client = self.client("m5")

        def change(action, card, **fields):
            asked = client.ask(action, "a" * 40, id=card, deps=[], **fields)
            self.assertEqual(asked["answer"]["decision"], "granted", card)
            client.report(asked, "committed", commit=self.tip())
        change("claim", "APP-0002", **{"from": "Ready"})
        change("finish", "APP-0002", **{"from": "In Progress", "to": "Done"})
        change("move", "APP-0006", **{"from": "Ready", "to": "Parked", "token": "human-review"})
        change("move", "APP-0004", **{"from": "In Progress", "to": "Blocked", "token": "vendor-reply"})
        asked = client.ask("reserve", "a" * 40, area="APP", count=2)
        client.report(asked, "committed", commit=self.tip(), ids=asked["answer"]["ids"])
        self.board("m5").save()
        self.stop()
        root = self.repos["win"]
        before = git(root, "status", "--porcelain"), git(root, "rev-parse", "HEAD")
        result = json.loads(self.cli("board_git.py", "--repo-root", root, "export", "--branch", "exported"))
        self.assertEqual((result["missing_text"], result["links_left"], result["not_in_state"]), ([], [], []))
        self.assertEqual((git(root, "status", "--porcelain"), git(root, "rev-parse", "HEAD")), before)
        self.cli("board_git.py", "--repo-root", root, "export", "--branch", "exported", fail=True)
        git(root, "switch", "-q", "exported")
        self.assertTrue(json.loads(self.cli("issue_board.py", "--repo-root", root, "validate", "--json"))["valid"])
        self.assertEqual((root / "docs/issues/NEXT_ID").read_text(), "APP-0009\n")
        cards, _ = board_model.read_cards(root, self.config)
        self.assertEqual({i: c.fields["status"] for i, c in cards.items()}, {
            "APP-0001": "Done", "APP-0002": "Done", "APP-0003": "Ready", "APP-0004": "Blocked", "APP-0005": "Backlog",
            "APP-0006": "Parked"})
        self.assertEqual((cards["APP-0004"].fields["blocked_by"], cards["APP-0006"].fields["parked_on"]), ("vendor-reply", "human-review"))
        for path in [*(root / "docs").rglob("*.md")]:
            for target in issue_links(path):
                self.assertTrue((path.parent / target).resolve().is_file(), f"{path}: {target}")
        self.cli("issue_board.py", "--repo-root", root, "claim", "APP-0003")


def issue_links(path):
    return [part.split(")")[0] for part in path.read_text().split("](")[1:]]


if __name__ == "__main__":
    unittest.main()
