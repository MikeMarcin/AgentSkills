"""The board commands with the service attached: same results, and nothing goes unnoticed."""
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from types import SimpleNamespace
import unittest
from unittest import mock
import uuid

from test_board_git import LANES, GitCase
import test_board_service as service

import board_shadow  # noqa: E402
import issue_board  # noqa: E402
from board_service import rules  # noqa: E402
from board_service.server import Server  # noqa: E402
from board_service.store import Store  # noqa: E402
from project_fixtures import git  # noqa: E402

GOOD = [dict(criterion="works", outcome="pass", revision="r", evidence=dict(kind="command", detail="test"))]


class ShadowCase(GitCase):
    def home(self, machine):
        return self.base / ("home-" + machine)

    def attach(self, machine, url=None, project="fixture", **options):
        """What an owner does to enroll one machine."""
        folder = self.home(machine) / "board"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "settings.json").write_text(json.dumps(dict(
            url=url or self.url, token_file=str(self.token(machine)), projects={project: dict(dict(save=False), **options)})))

    def seed(self):
        """Board commands name the project by its own configuration, so enroll it under that name."""
        self.store.add_project("fixture")
        with self.store.write() as db:
            for machine in ("m5", "m4", "win"):
                db.execute("INSERT INTO grants VALUES(?,?,1)", (machine, "fixture"))
        super().seed()
        for machine in ("m5", "m4", "win"):
            self.attach(machine)
        self.shadow("m5", "enroll")

    def env(self, machine, session="s1"):
        return dict(os.environ, IMPLEMENT_RFC_HOME=str(self.home(machine)), CLAUDE_CODE_SESSION_ID=session)

    def run_script(self, machine, script, *args, session="s1"):
        return subprocess.run([sys.executable, "-B", service.SCRIPTS / script, "--repo-root", self.repos[machine], *map(str, args)],
                              capture_output=True, text=True, env=self.env(machine, session), timeout=60)

    def run_board(self, machine, *args, fail=False, **kw):
        result = self.run_script(machine, "issue_board.py", *args, "--json", **kw)
        self.assertEqual(result.returncode, int(fail), result.stdout + result.stderr)
        return json.loads(result.stdout)

    def shadow(self, machine, *args, code=0):
        result = self.run_script(machine, "board_shadow.py", *args)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout) if "report" not in args or "--json" in args else result.stdout

    def view(self, machine="m5"):
        return self.shadow(machine, "report", "--json")[0]

    def accept(self, decision="done", records=GOOD):
        path = self.base / f"acceptance-{uuid.uuid4().hex}.json"
        path.write_text(json.dumps(dict(approved=True, decision=decision, records=records)))
        return path

    def commit(self, machine, message="By hand", push=True):
        git(self.repos[machine], "add", "-A")
        git(self.repos[machine], "commit", "-qm", message)
        if push:
            git(self.repos[machine], "push", "-q", "origin", "main")
        return git(self.repos[machine], "rev-parse", "HEAD")

    def by_hand(self, machine, card, status):
        root = self.repos[machine]
        (path,) = (root / "docs/issues").glob(f"*/{card}-*.md")
        target = root / "docs/issues" / LANES[status] / path.name
        target.parent.mkdir(exist_ok=True)
        text = re.sub(r'^status: .*$', f'status: "{status}"', path.read_text(), flags=re.M)
        path.unlink()
        target.write_text(text)

    def results(self, **expected):
        self.assertEqual(self.view()["totals"], {k.replace("_", "-"): v for k, v in expected.items()})


class SameResults(ShadowCase):
    """RFC-ASK-0036-AC01 and AC02."""

    def script(self, root, home):
        """Every board command, succeeding and failing. Returns what a caller could observe."""
        env = dict(os.environ, IMPLEMENT_RFC_HOME=str(home), CLAUDE_CODE_SESSION_ID="s1")
        seen, slowest = [], 0
        draft = root.parent / f"{root.name}-draft.md"
        draft.write_text('---\nschema: "implement-rfc.card.v1"\nid: "DRAFT-0001"\ntitle: "New"\nstatus: "Backlog"\nrfcs: []\n'
                         'depends_on: []\nmetadata: {"filing_id":"0f0e0d0c-0b0a-4908-8706-050403020100"}\n---\n\n# New\n')
        good, bad = self.accept(), self.accept(records=[])

        def run(script, *args):
            nonlocal slowest
            began = time.monotonic()
            result = subprocess.run([sys.executable, "-B", service.SCRIPTS / script, "--repo-root", root, *map(str, args)],
                                    capture_output=True, text=True, env=env, timeout=60)
            slowest = max(slowest, time.monotonic() - began)
            seen.append((list(map(str, args[:2])), result.returncode, result.stdout, result.stderr))

        def save():
            if git(root, "status", "--porcelain"):
                git(root, "add", "-A")
                git(root, "commit", "-qm", "Save")
        board = "issue_board.py"
        run(board, "allocate", "--count", "2", "--reserve-for", "pack", "--dry-run", "--json")
        run(board, "allocate", "--count", "2", "--reserve-for", "pack", "--json")
        run(board, "claim", "APP-0002")
        save()
        run(board, "claim", "APP-0002", "--json")
        run(board, "claim", "APP-0002", "--json")
        run(board, "claim", "APP-9999")
        run(board, "claim", "APP-0005")
        run(board, "finish", "APP-0002", "--acceptance", bad)
        run(board, "finish", "APP-0002", "--acceptance", root / "missing.json", "--json")
        run(board, "finish", "APP-0002", "--acceptance", good, "--json")
        run(board, "move", "APP-0002", "--to", "20-ready")
        run(board, "move", "APP-0006", "--to", "40-parked", "--parked-on", "human-review", "--json")
        run(board, "claim", "APP-0003")
        save()
        run(board, "move", "APP-0006", "--to", "nowhere", "--json")
        run("file_issue.py", "--apply", draft)
        save()
        run("file_issue.py", "--apply", draft)
        save()
        run("file_issue.py", "--apply", draft)
        (root / "staged.txt").write_text("x")
        git(root, "add", "staged.txt")
        run(board, "claim", "APP-0003", "--json")
        run(board, "validate", "--json")
        text = json.dumps(seen)
        for path, name in ((root, "ROOT"), (good, "GOOD"), (bad, "BAD"), (draft, "DRAFT")):
            # A Windows path has its backslashes doubled by each level of JSON or quoting around it.
            for level in (8, 4, 2, 1):
                text = text.replace(str(path).replace("\\", "\\" * level), name)
            text = text.replace(path.as_posix(), name)

        def plain(value):
            value = re.sub(r'--[0-9a-f]{12}\.json', "--UNIQUE.json", value)
            return re.sub(r'\b[0-9a-f]{40}\b', "COMMIT", value)
        tree = {}
        for path in sorted(p for p in root.rglob("*") if p.is_file() and ".git" not in p.relative_to(root).parts):
            value = plain(path.read_text())
            tree[plain(str(path.relative_to(root)))] = re.sub(r'"created": "[^"]*"', '"created": "TIME"', value)
        history = [line for line in git(root, "log", "--format=%an|%s", "--name-status").splitlines()]
        return plain(text), tree, plain("\n".join(history)), git(root, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/tags",
                                                                  "refs/remotes"), git(root, "stash", "list"), slowest

    def compare(self, url=None, **options):
        git(self.clone("plain"), "config", "user.name", "m4")
        *expected, usual = self.script(self.repos["plain"], self.base / "no-home")
        self.assertFalse((self.base / "no-home").exists(), "a machine with no settings gets no files")
        self.attach("m4", url=url, **options)
        *actual, slowest = self.script(self.repos["m4"], self.home("m4"))
        codes = [row[1] for row in json.loads(expected[0])]
        self.assertGreater(codes.count(0), 8)
        self.assertGreater(codes.count(1), 6)
        for name, a, b in zip(("output", "files", "history", "refs", "stash"), expected, actual):
            self.assertEqual(a, b, name)
        self.assertLess(slowest - usual, 2.0)

    def test_healthy(self):
        self.compare()
        self.assertEqual(self.view("m4")["totals"], {"agree": 11, "void": 2})

    def test_healthy_and_saving_in_the_background(self):
        self.compare(save=True)
        deadline = time.time() + 60
        while time.time() < deadline:
            if self.view("m4")["unsaved"]["seconds"] == 0 and not (self.state("m4") / "sync.lock").exists():
                break
            time.sleep(0.2)
        self.assertEqual(self.view("m4")["last_sync"]["problems"], [])
        self.assertTrue(self.tip("board-state"))
        self.assertEqual(git(self.remote, "log", "--format=%s", "main").count("Board checkpoint"), 0, "checked only")

    def state(self, machine):
        (folder,) = (self.home(machine) / "board/state").iterdir()
        return folder

    def test_stopped(self):
        self.stop()
        self.compare()
        waiting = [json.loads(p.read_text()) for p in (self.state("m4") / "pending").glob("*.json")]
        self.assertEqual((len(waiting), all("report" in w for w in waiting)), (13, True))
        self.start(self.port)
        git(self.repos["m4"], "push", "-q", "origin", "main")
        self.assertEqual(self.shadow("m4", "sync")["waiting"], 0)
        self.assertEqual(self.view("m4")["totals"], {"late": 13})
        self.assertEqual(self.view("m4")["answered_percent"], 0)

    def broken(self, mode):
        _, client = service.ClientSafety.hostile(self, mode)
        self.compare(url=client.base.split("/v1/")[0])

    def test_slow(self):
        self.broken("drip")

    def test_garbage(self):
        self.broken("garbage")

    def test_redirect(self):
        self.broken("redirect")

    def test_unwritable_state_and_bad_settings(self):
        self.attach("m4")
        (self.home("m4") / "board/state").write_text("in the way")
        self.compare()
        settings = self.home("m4") / "board/settings.json"
        for text in ("{", "[]", '{"projects":{"fixture":{}}}', '{"projects":{"fixture":7}}'):
            settings.write_text(text)
            self.assertEqual(self.run_script("m4", "issue_board.py", "claim", "APP-9999").returncode, 1)

    def test_a_project_that_is_not_enrolled_sends_and_writes_nothing(self):
        """RFC-ASK-0036-AC02."""
        handler, client = service.ClientSafety.hostile(self, "garbage")
        self.clone("plain")
        self.attach("m4", url=client.base.split("/v1/")[0], project="someone-else", save=True)
        before = sorted(self.home("m4").rglob("*"))
        self.script(self.repos["m4"], self.home("m4"))
        self.assertEqual(handler.seen, [])
        self.assertEqual(sorted(self.home("m4").rglob("*")), before)
        self.assertEqual(git(self.repos["m4"], "for-each-ref", "refs/board"), "")


class Noticing(ShadowCase):
    """RFC-ASK-0036-AC05."""

    def test_changes_made_without_the_commands_are_unseen(self):
        self.run_board("m5", "claim", "APP-0002")
        git(self.repos["m5"], "push", "-q", "origin", "main")
        self.by_hand("m5", "APP-0006", "In Progress")
        first = self.commit("m5")
        self.by_hand("m5", "APP-0006", "Done")
        second = self.commit("m5")
        found = self.shadow("m5", "reconcile")
        self.assertEqual(found["matched"], 1)
        self.assertEqual([(f["card"], f["status"], f["commit"], f["result"]) for f in found["findings"]],
                         [("APP-0006", "In Progress", first, "unseen"), ("APP-0006", "Done", second, "unseen")])
        self.results(agree=1, unseen=2)
        # One miss does not cause later ones: the service now follows Git.
        self.assertEqual(self.item("APP-0006")["status"], "Done")
        self.assertEqual(self.item("APP-0002")["owner"]["machine"], "m5")
        self.assertEqual(self.shadow("m5", "reconcile")["findings"], [])
        self.assertIn("APP-0006  unseen", self.shadow("m5", "report"))

    def item(self, card):
        return self.client("m5", project="fixture").send("items?id=" + card)["items"][card]

    def serve_here(self):
        """Run the service inside the test, so that its answers can be tampered with."""
        self.stop()
        server = Server(("127.0.0.1", 0), Store(self.data / "board.sqlite"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.url = f"http://127.0.0.1:{server.server_address[1]}"
        self.attach("m5")

    def test_an_answer_that_came_too_late_counts_as_no_answer(self):
        self.serve_here()
        real = Store.ask

        def slow(*args):
            reply = real(*args)
            time.sleep(1.5)
            return reply
        with mock.patch.object(Store, "ask", slow):
            self.run_board("m5", "claim", "APP-0002")
        self.shadow("m5", "sync")
        self.results(late=1)
        self.assertEqual(self.view()["answered_percent"], 0)
        self.assertEqual(self.item("APP-0002")["owner"]["machine"], "m5")

    def test_deliberately_wrong_answers_are_reported(self):
        self.serve_here()
        with mock.patch.object(rules, "decide", lambda *a: dict(decision="refused", reason="dependencies", blocker=None)):
            self.run_board("m5", "claim", "APP-0002")
        with mock.patch.object(rules, "decide", lambda *a: dict(decision="granted")):
            self.run_board("m5", "claim", "APP-0005", fail=True)
            self.run_board("m5", "move", "APP-0005", "--to", "20-ready", fail=True)
            self.run_board("m5", "move", "APP-0001", "--to", "20-ready", fail=True)
        self.results(wrong_refusal=1, wrong_grant=3)
        self.assertEqual([o["card"] for o in self.view()["open"]], ["APP-0002", "APP-0005", "APP-0005", "APP-0001"])

    def test_two_machines_claiming_one_card_is_the_conflict_this_exists_to_catch(self):
        self.run_board("m5", "claim", "APP-0002")
        self.run_board("m4", "claim", "APP-0002")
        self.results(agree=1, conflict=1)
        (item,) = self.view()["open"]
        self.assertEqual((item["card"], item["machine"], item["detail"]), ("APP-0002", "m4", "already-claimed"))
        self.shadow("m5", "settle", str(item["seq"]), "conflict", "--reason", "both-claimed")
        self.assertEqual(self.view()["open"], [])
        self.results(agree=1, conflict=1)

    def test_moves_and_reservations_are_matched_once_somebody_commits_them(self):
        ids = self.run_board("m5", "allocate", "--count", "2", "--reserve-for", "pack")["ids"]
        self.run_board("m5", "move", "APP-0006", "--to", "10-backlog")
        self.assertEqual([a["card"] for a in self.view()["ahead"]], ["APP-0006"])
        # A pack: cards written by hand under numbers the service gave out.
        text = (self.repos["m5"] / "docs/issues/20-ready/APP-0003-card.md").read_text()
        for card in ids:
            (self.repos["m5"] / f"docs/issues/10-backlog/{card}-new.md").write_text(text.replace("APP-0003", card).replace("Ready", "Backlog"))
        commit = self.commit("m5")
        found = self.shadow("m5", "reconcile")
        self.assertEqual((found["matched"], [f["detail"] for f in found["findings"]]), (2, ["new-card", "new-card"]))
        self.results(agree=2, imported=2)
        self.assertEqual((self.view()["ahead"], self.view()["open"]), ([], []))
        self.assertEqual(self.item(ids[0])["status"], "Backlog")
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT git_commit FROM items WHERE project='fixture' AND id='APP-0006'").fetchone()[0], commit)

    def test_numbers_taken_by_hand_are_unseen(self):
        (self.repos["m5"] / "docs/issues/NEXT_ID").write_text("APP-0020\n")
        self.commit("m5")
        self.assertEqual([(f["card"], f["detail"]) for f in self.shadow("m5", "reconcile")["findings"]], [("APP-0019", "counter")])
        self.assertEqual(self.client("m5", project="fixture").ask("reserve", "a" * 40, area="APP", count=1)["answer"]["ids"], ["APP-0020"])

    def test_work_not_on_main_yet_is_ahead_and_survives_a_rebase(self):
        self.run_board("m5", "claim", "APP-0002")
        self.by_hand("m4", "APP-0006", "Backlog")
        self.commit("m4")
        self.assertEqual(self.shadow("m4", "reconcile")["matched"], 0)
        self.assertEqual(self.item("APP-0002")["status"], "In Progress")
        self.assertEqual([(a["card"], a["machine"]) for a in self.view()["ahead"]], [("APP-0002", "m5")])
        self.pull("m5")
        git(self.repos["m5"], "push", "-q", "origin", "main")
        found = self.shadow("m4", "reconcile")
        self.assertEqual((found["matched"], found["findings"]), (1, []))
        self.assertEqual(self.view()["ahead"], [])
        self.assertEqual(self.item("APP-0002")["owner"]["machine"], "m5", "the machine that reconciles owns nothing")

    def test_a_late_report_explains_what_looked_unseen(self):
        port = self.port
        self.stop()
        self.run_board("m5", "claim", "APP-0002")
        git(self.repos["m5"], "push", "-q", "origin", "main")
        self.start(port)
        self.pull("m4")
        self.assertEqual(len(self.shadow("m4", "reconcile")["findings"]), 1)
        self.results(unseen=1)
        self.shadow("m5", "sync")
        self.results(late=2)
        self.assertEqual(self.view()["open"], [])
        self.assertEqual(self.item("APP-0002")["status"], "In Progress")

    def test_a_late_claim_cannot_undo_a_newer_status_from_git(self):
        port = self.port
        self.stop()
        self.run_board("m5", "claim", "APP-0002")
        git(self.repos["m5"], "push", "-q", "origin", "main")
        self.start(port)
        self.pull("m4")
        self.by_hand("m4", "APP-0002", "Done")
        self.commit("m4")
        self.shadow("m4", "reconcile")
        self.shadow("m5", "sync")
        self.assertEqual(self.item("APP-0002")["status"], "Done")
        self.assertEqual([(o["result"], o["to"]) for o in self.view()["open"]], [("unseen", "Done")])

    def test_abandoned_work_can_be_settled(self):
        self.run_board("m5", "move", "APP-0006", "--to", "10-backlog")
        git(self.repos["m5"], "checkout", "-q", "--", ".")
        git(self.repos["m5"], "clean", "-qfd")
        (item,) = self.view()["ahead"]
        self.shadow("m5", "settle", str(item["seq"]), "void", "--reason", "discarded")
        self.by_hand("m4", "APP-0003", "Backlog")
        self.commit("m4")
        self.shadow("m4", "reconcile")
        self.assertEqual(self.item("APP-0006")["status"], "Ready")

    def test_a_commit_that_fails_after_the_files_moved(self):
        hook = self.repos["m5"] / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        self.run_board("m5", "claim", "APP-0002", fail=True)
        hook.unlink()
        self.commit("m5", "Claim after the hook")
        found = self.shadow("m5", "reconcile")
        self.assertEqual((found["matched"], found["findings"]), (1, []))
        self.results(agree=1)

    def test_changes_through_a_merge_are_seen_once(self):
        root = self.repos["m5"]
        git(root, "switch", "-qc", "topic")
        self.by_hand("m5", "APP-0006", "Backlog")
        self.commit("m5", push=False)
        git(root, "switch", "-q", "main")
        (root / "code.txt").write_text("x")
        self.commit("m5", push=False)
        git(root, "merge", "-q", "--no-ff", "-m", "Merge", "topic")
        git(root, "push", "-q", "origin", "main")
        self.assertEqual([f["card"] for f in self.shadow("m5", "reconcile")["findings"]], ["APP-0006"])

    def test_history_rewritten_or_reconciled_elsewhere(self):
        self.by_hand("m5", "APP-0006", "Backlog")
        self.commit("m5")
        self.shadow("m5", "reconcile")
        stale = dict(previous="a" * 40, commit="b" * 40, changes=[], next={}, items=[])
        self.assertEqual(self.code(self.client("m4", project="fixture"), "reconcile", stale), 409)
        root = self.repos["m5"]
        git(root, "reset", "-q", "--hard", "HEAD~1")
        (root / "x").write_text("x")
        git(root, "add", "x")
        git(root, "commit", "-qm", "Other")
        git(root, "push", "-qf", "origin", "main")
        self.assertIn("no longer contains", self.shadow("m4", "reconcile", code=1)["error"])

    def test_reconciled_state_survives_a_rebuild(self):
        """RFC-ASK-0036-AC07, for the comparison itself."""
        self.run_board("m5", "claim", "APP-0002")
        git(self.repos["m5"], "push", "-q", "origin", "main")
        self.by_hand("m5", "APP-0006", "Backlog")
        self.commit("m5")
        found = self.shadow("m5", "reconcile")
        self.shadow("m5", "settle", f"{self.view()['open'][0]['seq']}.0", "imported", "--reason", "agreed-with-owner")
        before = self.view()
        self.by_hand("m5", "APP-0003", "Backlog")
        self.commit("m5")  # Main moves on, and nobody has compared this yet.
        tool = self.board("m5")
        tool.client = self.client("m5", project="fixture")
        saved = tool.save()
        tool.checkpoint(saved["commit"], push=True)
        for source in ("board-state", "checkpoint"):
            other = Store(self.base / (source + ".sqlite"))
            other.restore(tool.dump(source))
            other.enroll("m9", ["fixture"])
            other.finish_restore("fixture")
            view = other.open("m9", "fixture")
            self.assertEqual(view["reconciled"], found["commit"])
            if source == "board-state":
                self.assertEqual((other.totals("m9", "fixture")["totals"], view["open"]), (before["totals"], before["open"]))
            # Only what happened since the last comparison may be found.
            body = dict(board_shadow.main_board(tool, self.tip()), previous=found["commit"], commit=self.tip(),
                        changes=board_shadow.main_changes(tool, found["commit"], self.tip()))
            self.assertEqual([f["card"] for f in other.reconcile("m9", "fixture", body)["findings"]], ["APP-0003"])


class Syncing(ShadowCase):
    def test_a_machine_makes_its_token_once(self):
        first, second = self.shadow("m5", "token"), self.shadow("m5", "token")
        self.assertEqual(first, second)
        path = self.home("m5") / "board/board.token"
        self.assertEqual(first["token_sha256"], hashlib.sha256(path.read_text().strip().encode()).hexdigest())
        self.assertNotIn(path.read_text().strip(), json.dumps(first))
        if os.name == "posix":
            self.assertEqual(path.stat().st_mode & 0o077, 0)

    def test_one_process_works_and_picks_up_what_arrives_meanwhile(self):
        self.attach("m5", save=True)
        jobs = [subprocess.Popen([sys.executable, "-B", service.SCRIPTS / "board_shadow.py", "--repo-root", self.repos["m5"], "sync"],
                                 stdout=subprocess.PIPE, text=True, env=self.env("m5")) for _ in range(5)]
        results = [json.loads(j.communicate(timeout=60)[0]) for j in jobs]
        self.assertTrue(any("save" in r for r in results))
        (state,) = (self.home("m5") / "board/state").iterdir()
        self.assertFalse((state / "sync.lock").exists() or (state / "sync.want").exists())
        self.assertEqual(self.view()["last_sync"]["problems"], [])
        # A lock left by a process that died does not stop saving for good.
        (state / "sync.lock").touch()
        self.assertEqual(self.shadow("m5", "sync")["result"], "another process is syncing")
        os.utime(state / "sync.lock", (time.time() - 3600,) * 2)
        self.assertIn("save", self.shadow("m5", "sync"))

    def test_many_processes_can_share_one_state_folder(self):
        """Windows refuses a file that another process is using. Nobody may fail or leave the lock behind."""
        code = ("import sys, time; from pathlib import Path; sys.path.insert(0, sys.argv[1]);"
                "import board_client as c, board_shadow as s; d = Path(sys.argv[2]); end = time.time() + 3\n"
                "while time.time() < end:\n"
                "    c.insist((d / 'sync.want').touch); c.save(d / 'x.json', {'n': 1}); assert c.read(d / 'x.json') == {'n': 1}\n"
                "    with s.only_one(d) as mine:\n"
                "        if mine: c.insist(lambda: (d / 'sync.want').unlink(missing_ok=True))\n")
        shared = self.base / "shared"
        shared.mkdir()
        jobs = [subprocess.Popen([sys.executable, "-B", "-c", code, service.SCRIPTS, shared], stderr=subprocess.PIPE, text=True) for _ in range(6)]
        self.assertEqual([j.communicate(timeout=60)[1] for j in jobs], [""] * 6)
        self.assertFalse((shared / "sync.lock").exists())

    def test_failures_are_kept_for_the_report(self):
        shutil.move(self.remote, self.base / "gone.git")
        self.shadow("m5", "sync", code=1)
        self.assertIn("last sync, save", self.shadow("m5", "report"))
        self.stop()
        self.assertIn("fixture: ", self.shadow("m5", "report", code=1))

    def test_a_personal_tracker_is_never_compared(self):
        import allocation
        with mock.patch.dict(os.environ, self.env("m5")), mock.patch.object(board_shadow, "begin") as begin:
            allocation.allocate(self.repos["m5"], self.config, area=None, count=1, reserve_for="mine", shadow=False)
            begin.assert_not_called()
            allocation.allocate(self.repos["m5"], self.config, area=None, count=1, reserve_for="ours")
            begin.assert_called_once()
            begin.reset_mock()
            context = SimpleNamespace(mode="personal", source_root=self.repos["m5"], workflow_root=self.repos["m5"], runtime_root=self.base / "runtime",
                                      config=self.config)
            root = ["--repo-root", str(self.repos["m5"])]
            with mock.patch.object(issue_board.project_config, "resolve_context", return_value=context), \
                    mock.patch.dict(sys.modules, personal_lanes=mock.Mock(unsafe=True)), contextlib.redirect_stdout(io.StringIO()):
                self.commit("m5", push=False)
                self.assertEqual(issue_board.main([*root, "allocate", "--reserve-for", "own"]), 0)
                self.commit("m5", push=False)
                self.assertEqual(issue_board.main([*root, "claim", "APP-0002"]), 0)
                self.assertEqual(issue_board.main([*root, "move", "APP-0006", "--to", "10-backlog"]), 0)
            begin.assert_not_called()


if __name__ == "__main__":
    unittest.main()
