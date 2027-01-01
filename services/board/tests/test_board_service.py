"""The service and its clients as separate processes. Loopback and temporary files only."""
from contextlib import closing
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[3]
SERVICE = ROOT / "services/board"
SCRIPTS = ROOT / "skills/spec-toolkit-core/scripts"
sys.path[:0] = [str(SERVICE), str(SCRIPTS)]

from board_client import BoardClient  # noqa: E402
from board_service import backups  # noqa: E402
from board_service.store import Store  # noqa: E402

COMMIT = "a" * 40
STATUSES = ["Inbox", "Backlog", "Blocked"]
CARDS = {"APP-0001": "Done", "APP-0002": "Ready", "APP-0003": "Ready", "APP-0004": "In Progress",
         "APP-0005": "Backlog"}

RACER = """
import json, sys, time
sys.path.insert(0, sys.argv[1])
from board_client import BoardClient
url, token, state, worktree, start, kind, target = sys.argv[2:]
client = BoardClient(url, open(token).read().strip(), "demo", state, worktree, worktree)
time.sleep(max(0, float(start) - time.time()))
if kind == "claim":
    ask = client.ask("claim", "a" * 40, id=target, deps=[], **{"from": "Ready"})
else:
    ask = client.ask("reserve", "a" * 40, area="APP", count=3)
if ask["answer"] is None:  # Too slow under load. Repeating the question gives the original answer.
    ask["answer"] = client.send("ask", ask["ask"])["answer"]
print(json.dumps(ask))
"""


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.data = self.base / "data"
        self.data.mkdir(mode=0o700)
        self.store = Store(self.data / "board.sqlite")
        self.store.add_project("demo")
        self.store.add_project("other")
        self.enroll("m5", "demo", seed=True)
        self.enroll("m4", "demo")
        self.enroll("win", "demo")
        self.enroll("outsider", "other", seed=True)
        self.start()
        self.seed()

    def admin(self, *args, fail=False):
        result = subprocess.run([sys.executable, "-B", "-m", "board_service", "--data", self.data, *map(str, args)],
                                cwd=SERVICE, capture_output=True, text=True)
        self.assertEqual(result.returncode, int(fail), result.stderr)
        return result

    def enroll(self, machine, project, seed=False):
        self.token(machine).write_text(self.store.enroll(machine, [project], seed))

    def token(self, machine):
        return self.base / (machine + ".token")

    def start(self, port=0):
        self.server = subprocess.Popen(
            [sys.executable, "-B", "-m", "board_service", "--data", self.data, "serve", "--port", str(port)],
            cwd=SERVICE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.stop, self.server)
        self.port = int(self.server.stdout.readline().split()[1])
        self.url = f"http://127.0.0.1:{self.port}"

    def stop(self, server=None):
        server = server or self.server
        if server.poll() is None:
            server.kill()
            server.wait(timeout=10)
        server.stdout.close()

    def client(self, machine, session="s1", project="demo", url=None):
        return BoardClient(url or self.url, self.token(machine).read_text().strip(), project,
                           self.base / ("state-" + machine), "tree", session)

    def seed(self, **change):
        body = dict(commit=COMMIT, next={"APP": 6}, deferring=STATUSES,
                    items=[dict(id=i, status=s) for i, s in CARDS.items()])
        return self.client("m5").send("seed", dict(body, **change))

    def claim(self, client, card="APP-0002", deps=(), **kw):
        return client.ask("claim", COMMIT, id=card, deps=list(deps), **{"from": "Ready"}, **kw)

    def item(self, card="APP-0002"):
        return self.client("m5").send("items?id=" + card)["items"][card]

    def code(self, client, route, body=None):
        with self.assertRaises(urllib.error.HTTPError) as caught:
            client.send(route, body)
        caught.exception.close()
        return caught.exception.code


class Decisions(Case):
    def test_second_machine_is_refused_and_git_conflict_is_caught(self):
        a, b = self.client("m5"), self.client("m4")
        first, second = self.claim(a), self.claim(b)
        self.assertEqual(first["answer"]["decision"], "granted")
        self.assertEqual(second["answer"]["reason"], "claim-pending")
        # Git on the second machine has not seen the first claim, so it commits too,
        # and happens to report first. The correct grant must not take the blame.
        self.assertEqual(b.report(second, "committed", commit="b" * 40)["result"], "conflict")
        self.assertEqual(a.report(first, "committed", commit=COMMIT)["result"], "agree")
        self.assertEqual(self.item()["status"], "In Progress")
        self.assertEqual(self.item()["generation"], 1)

    def test_refusal_caused_by_an_abandoned_claim_is_the_services_mistake(self):
        for order in ("before", "after"):
            with self.subTest(order):
                card = "APP-0002" if order == "before" else "APP-0003"
                a, b = self.client("m5", order), self.client("m4", order)
                first, second = self.claim(a, card), self.claim(b, card)
                if order == "before":
                    a.report(first, "failed", reason="index-not-empty")
                b.report(second, "committed", commit=COMMIT)
                if order == "after":
                    a.report(first, "failed", reason="index-not-empty")
                final = b.send("operations/" + second["ask"]["key"])
                self.assertEqual((final["result"], final["detail"]), ("wrong-refusal", "blocker-withdrawn"))

    def test_board_rules(self):
        a, b = self.client("m5"), self.client("m4")
        self.assertEqual(self.claim(a, "APP-0004")["answer"]["reason"], "already-claimed")
        self.assertEqual(self.claim(a, "APP-0099")["answer"]["reason"], "unknown-card")
        self.assertEqual(self.claim(a, "APP-0003", ["APP-0002"])["answer"]["reason"], "dependencies")
        self.assertEqual(self.claim(a, "APP-0003", ["APP-0001"])["answer"]["decision"], "granted")
        self.assertEqual(self.claim(a, "APP-0005")["answer"]["reason"], "stale-view")
        done = dict(id="APP-0001", deps=[], to="Ready", **{"from": "Done"})
        self.assertEqual(a.ask("move", COMMIT, **done)["answer"]["reason"], "terminal")
        mine = self.claim(a)
        a.report(mine, "committed", commit=COMMIT)
        finish = dict(id="APP-0002", deps=[], to="Done", **{"from": "In Progress"})
        self.assertEqual(b.ask("finish", COMMIT, **finish)["answer"]["reason"], "held-elsewhere")
        # A later session on the owning machine may finish, as Git allows today.
        later = self.client("m5", "s2")
        ask = later.ask("finish", COMMIT, **finish)
        self.assertEqual(later.report(ask, "committed", commit=COMMIT)["result"], "agree")
        self.assertEqual((self.item()["status"], self.item()["owner"]), ("Done", None))
        self.assertEqual(self.claim(b, "APP-0003", ["APP-0002"])["answer"]["reason"], "claim-pending")

    def test_wrong_answers_are_blamed_on_the_service(self):
        a = self.client("m5")
        blocked = self.claim(a, "APP-0003", ["APP-0002"])
        self.assertEqual(a.report(blocked, "committed", commit=COMMIT)["result"], "wrong-refusal")
        granted = self.claim(a)
        self.assertEqual(a.report(granted, "refused", reason="not-ready")["result"], "wrong-grant")

    def test_lapsed_grant_that_lets_two_claims_through_is_a_wrong_grant(self):
        now = [1000.0]
        store = Store(self.data / "board.sqlite", clock=lambda: now[0])

        def ask(key, session):
            return store.ask("m5" if session == "a" else "m4", "demo", {
                "key": key * 32, "action": "claim", "session": session, "worktree": "t", "base": COMMIT,
                "id": "APP-0002", "from": "Ready", "deps": []})
        self.assertEqual(ask("1", "a")["answer"]["decision"], "granted")
        now[0] += 14 * 60
        self.assertEqual(ask("2", "b")["answer"]["decision"], "refused")
        now[0] += 2 * 60
        self.assertEqual(ask("3", "b")["answer"]["decision"], "granted")
        self.assertEqual(store.totals("m5", "demo")["totals"], {"unreported": 1, "waiting": 2})
        store.report("m4", "demo", dict(key="3" * 32, outcome="committed", commit=COMMIT))
        result = store.report("m5", "demo", dict(key="1" * 32, outcome="committed", commit=COMMIT))
        self.assertEqual(result["result"], "wrong-grant")

    def test_reservations(self):
        a, b = self.client("m5"), self.client("m4")

        def reserve(client, count=1):
            return client.ask("reserve", COMMIT, area="APP", count=count)
        first, second = reserve(a, 2), reserve(b)
        self.assertEqual(first["answer"]["ids"], ["APP-0006", "APP-0007"])
        self.assertEqual(second["answer"]["ids"], ["APP-0008"])
        together = reserve(b)
        self.assertEqual(together["answer"]["ids"], ["APP-0009"], "one session may reserve twice at once")
        b.report(together, "failed", reason="dirty")
        a.report(first, "committed", commit=COMMIT, ids=first["answer"]["ids"])
        reused = b.report(second, "committed", commit=COMMIT, ids=["APP-0007"])
        self.assertEqual((reused["result"], reused["detail"]), ("conflict", "duplicate-id"))
        # Git gives out a lower number only because the other reservation came to nothing.
        first, second = reserve(a), reserve(b)
        a.report(first, "failed", reason="dirty")
        lower = b.report(second, "committed", commit=COMMIT, ids=first["answer"]["ids"])
        self.assertEqual((lower["result"], lower["detail"]), ("agree", "known-reservation"))
        ahead = reserve(a)
        self.assertEqual(a.report(ahead, "committed", commit=COMMIT, ids=["APP-0050"])["result"], "unseen")
        below = reserve(a)
        self.assertEqual(a.report(below, "committed", commit=COMMIT, ids=["APP-0002"])["result"], "conflict")
        filed = a.ask("file", COMMIT, id="APP-0050", deps=[])
        self.assertEqual(a.report(filed, "committed", commit=COMMIT)["result"], "agree")
        self.assertEqual(self.item("APP-0050")["status"], "Backlog")
        self.assertEqual(b.ask("file", COMMIT, id="APP-0050", deps=[])["answer"]["reason"], "id-in-use")
        self.assertEqual(b.ask("file", COMMIT, id="APP-0900", deps=[])["answer"]["reason"], "not-reserved")

    def test_recorded_history_of_duplicate_ids(self):
        """RFC-ASK-0036-AC03. Every ID that Git gave to two unrelated pieces of work.

        The fixture leaves out MASK-0107 to 0112, one block renumbered by hand after an
        earlier collision."""
        history = json.loads(Path(__file__).with_name("duplicate_reservations.json").read_text())
        caught = set()
        for area, receipts in history.items():
            project = area.lower()
            self.store.add_project(project)
            for machine in ("x", "y"):
                self.enroll(f"{machine}-{project}", project, seed=True)
            low = min(int(i[-4:]) for r in receipts for i in r["ids"])
            clients = [self.client(f"{m}-{project}", project=project) for m in ("x", "y")]
            clients[0].send("seed", dict(commit=COMMIT, next={area: low}, deferring=[], items=[]))
            given = set()
            for turn, receipt in enumerate(sorted(receipts, key=lambda r: r["created"])):
                client = clients[turn % 2]
                ask = client.ask("reserve", COMMIT, area=area, count=len(receipt["ids"]))
                self.assertFalse(given & set(ask["answer"]["ids"]), "offered an ID already in use")
                result = client.report(ask, "committed", commit=COMMIT, ids=receipt["ids"])["result"]
                repeated = given & set(receipt["ids"])
                self.assertEqual(result == "conflict", bool(repeated), (receipt, result))
                caught |= repeated
                given |= set(receipt["ids"])
        self.assertEqual(len(caught), 12)


class Races(Case):
    def race(self, kind, target, rounds):
        start = time.time() + 1.5
        jobs = [subprocess.Popen(
            [sys.executable, "-B", "-c", RACER, SCRIPTS, self.url, self.token(m), self.base / f"race-{m}-{n}",
             f"{m}-{n}", str(start), kind, target], stdout=subprocess.PIPE, text=True)
            for m in ("m5", "m4", "win") for n in range(rounds)]
        return [json.loads(job.communicate(timeout=60)[0]) for job in jobs]

    def test_one_claim_wins(self):
        for card in ("APP-0002", "APP-0003"):
            asks = self.race("claim", card, 4)
            self.assertTrue(all(a["answer"] for a in asks), "every racer needs an answer")
            self.assertEqual([a["answer"]["decision"] for a in asks].count("granted"), 1)

    def test_reservations_never_overlap(self):
        asks = self.race("reserve", "-", 4)
        ids = [i for a in asks for i in a["answer"]["ids"]]
        self.assertEqual(len(ids), 36)
        self.assertEqual(len(set(ids)), 36)

    def test_lost_reply_and_killed_service(self):
        """The service dies after deciding and before the client hears."""
        a = self.client("m5")
        body = dict(key="c" * 32, action="claim", base=COMMIT, worktree="tree", session="s1", id="APP-0002",
                    deps=[], **{"from": "Ready"})
        data = json.dumps(body).encode()
        with socket.create_connection(("127.0.0.1", self.port)) as raw:
            raw.sendall(b"POST /v1/projects/demo/ask HTTP/1.1\r\nHost: x\r\nAuthorization: Bearer "
                        + a.token.encode() + b"\r\nContent-Length: " + str(len(data)).encode() + b"\r\n\r\n" + data)
            deadline = time.time() + 10
            while time.time() < deadline:
                with closing(sqlite3.connect(self.data / "board.sqlite")) as db:
                    if db.execute("SELECT count(*) FROM operations").fetchone()[0]:
                        break
                time.sleep(0.01)
            self.stop()
        self.start()
        self.assertEqual(self.claim(self.client("m4"))["answer"]["reason"], "claim-pending")
        replay = self.client("m5").send("ask", body)
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["answer"]["decision"], "granted")
        self.assertEqual(self.code(self.client("m5"), "ask", dict(body, id="APP-0003")), 409)

    def test_replayed_receipt_shows_the_current_owner(self):
        a, b = self.client("m5"), self.client("m4")
        ask = self.claim(a)
        report = dict(key=ask["ask"]["key"], outcome="committed", commit=COMMIT)
        first = a.send("report", report)
        for frm, to in (("In Progress", "Ready"), ("Ready", "In Progress")):
            client = a if to == "Ready" else b
            move = client.ask("move", COMMIT, id="APP-0002", deps=[], to=to, **{"from": frm})
            client.report(move, "committed", commit=COMMIT)
        again = a.send("report", report)
        self.assertEqual((again["result"], again["replayed"]), (first["result"], True))
        self.assertEqual(again["current"]["owner"]["machine"], "m4")
        self.assertEqual(again["current"]["generation"], 2)
        self.assertEqual(self.code(a, "report", dict(report, commit="b" * 40)), 409)


class Access(Case):
    def test_tokens(self):
        """RFC-ASK-0036-AC06, the parts that need no deployment."""
        outsider = self.client("outsider")
        self.assertEqual(self.code(outsider, "items?id=APP-0001"), 404)
        self.assertEqual(self.code(self.client("m5", project="missing"), "items?id=APP-0001"), 404)
        self.assertIsNone(self.claim(outsider)["answer"])
        self.assertEqual(self.code(self.client("m4"), "seed", {
            "commit": COMMIT, "next": {}, "deferring": [], "items": []}), 404)
        revoked = self.client("m4")
        revoked.send("totals")
        self.admin("revoke", "m4")
        self.assertEqual(self.code(revoked, "totals"), 401)
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(self.url + "/v1/projects/demo/totals")
        caught.exception.close()
        self.assertEqual(caught.exception.code, 401)
        stored = b"".join(p.read_bytes() for p in self.data.iterdir())
        for machine in ("m5", "m4"):
            self.assertNotIn(self.token(machine).read_text().strip().encode(), stored)

    def test_titles_and_text_are_refused(self):
        a = self.client("m5")
        body = dict(key="d" * 32, action="claim", base=COMMIT, worktree="t", session="s", id="APP-0002", deps=[],
                    **{"from": "Ready"})
        self.assertEqual(self.code(a, "ask", dict(body, title="Secret plan")), 400)
        self.assertEqual(self.code(a, "ask", dict(body, session="has spaces")), 400)
        self.assertEqual(self.code(a, "ask", ["not", "an", "object"]), 400)
        self.assertEqual(self.code(a, "ask", dict(body, deps=["APP-0001"] * 20000)), 400)
        a.send("ask", body)
        for extra in (dict(reason="Free text here"), dict(title="x"), dict(commit="zz")):
            self.assertEqual(self.code(a, "report", dict(key="d" * 32, outcome="refused", **extra)), 400)
        self.assertEqual(self.code(a, "seed", {"commit": COMMIT, "next": {"APP": 9}, "deferring": [],
                                               "items": [dict(id="APP-0001", status="Done", title="x")]}), 400)

    def test_baseline_is_set_once(self):
        self.assertEqual(self.seed()["cards"], 5)
        self.assertEqual(self.code(self.client("m5"), "seed", {
            "commit": COMMIT, "next": {"APP": 9}, "deferring": [], "items": []}), 409)

    @unittest.skipUnless(os.name == "posix", "POSIX permissions")
    def test_operator_commands(self):
        self.admin("add-project", "third")
        self.admin("enroll", "cli", "--project", "third", "--seed", "--token-file", self.token("cli"))
        self.client("cli", project="third").send("seed", {"commit": COMMIT, "next": {}, "deferring": [], "items": []})
        self.assertEqual(self.token("cli").stat().st_mode & 0o077, 0)
        self.assertEqual((self.data).stat().st_mode & 0o077, 0)
        self.admin("enroll", "again", "--project", "demo", "--token-file", self.token("m5"), fail=True)
        self.admin("enroll", "m5", "--project", "demo", "--token-file", self.base / "unused", fail=True)
        self.assertFalse((self.base / "unused").exists())


    def test_registering_by_hash(self):
        secret = "T" * 43
        wanted = dict(projects=["demo", "late"], machines=[dict(
            name="desk", token_sha256=hashlib.sha256(secret.encode()).hexdigest(), projects=["late"])])
        for _ in range(2):  # Repeating it changes nothing.
            found = self.store.register(wanted)
        self.assertEqual(found["machines"]["desk"], dict(revoked=False, projects=["late"]))
        self.assertIn("late", found["projects"])
        self.token("desk").write_text(secret)
        self.assertEqual(self.code(self.client("desk"), "totals"), 404)
        self.client("desk", project="late").send("totals")
        wanted["machines"][0]["projects"] = ["demo"]
        self.store.register(wanted)
        self.client("desk").send("totals")
        self.assertEqual(self.code(self.client("desk"), "seed", {"commit": COMMIT, "next": {}, "deferring": [], "items": []}), 404)
        other = dict(projects=["sneaked-in"], machines=[dict(wanted["machines"][0], token_sha256="0" * 64)])
        with self.assertRaises(ValueError):
            self.store.register(other)
        self.store.revoke("desk")
        with self.assertRaises(ValueError):
            self.store.register(wanted)
        self.assertNotIn("sneaked-in", self.store.register(dict(projects=[], machines=[]))["projects"], "all or nothing")


class Backups(Case):
    def test_one_a_day_and_old_ones_go_last(self):
        folder = self.base / "backups"
        folder.mkdir()
        (folder / "notes.txt").write_text("not a backup")
        (folder / "partial.sqlite").write_text("left by a crash")
        for day in ("2026-01-01", "2026-01-02", "2026-01-03", "2026-01-03"):
            backups.daily(self.store, folder, 2, day)
        kept = ["board-2026-01-02.sqlite", "board-2026-01-03.sqlite", "notes.txt"]
        self.assertEqual(sorted(p.name for p in folder.iterdir()), kept)
        with mock.patch.object(self.store, "backup", side_effect=OSError("disk full")), self.assertRaises(OSError):
            backups.daily(self.store, folder, 1, "2026-01-04")
        self.assertEqual(sorted(p.name for p in folder.iterdir()), kept, "a failure removes nothing")

    def test_going_back_cannot_give_a_card_out_twice(self):
        a, b = self.client("m5"), self.client("m4")
        copy = self.base / "copy.sqlite"
        self.admin("backup", copy)
        a.report(self.claim(a), "committed", commit=COMMIT)
        self.stop()
        self.admin("restore-backup", copy)
        self.start(self.port)
        self.assertIsNone(self.claim(b)["answer"], "it must not answer before the machines have caught it up")
        self.assertEqual(len(list(self.data.glob("board.sqlite.replaced-*Z"))), 1)
        for client in (a, b):
            client.recover()
        self.assertEqual(json.loads(self.admin("finish-restore", "demo").stdout)["gaps"], [])
        self.assertEqual(self.claim(b)["answer"]["reason"], "already-claimed")

    def test_a_damaged_backup_replaces_nothing(self):
        copy = self.base / "copy.sqlite"
        copy.write_bytes(b"SQLite format 3" + b"\0" * 5000)
        self.admin("restore-backup", copy, fail=True)
        self.client("m5").send("totals")


class Hostile(BaseHTTPRequestHandler):
    mode, seen = "", []

    def log_message(self, *args):
        pass

    def do_POST(self):
        self.seen.append((self.path, self.headers.get("Authorization")))
        if self.mode == "redirect":
            self.send_response(302)
            self.send_header("Location", f"http://127.0.0.1:{self.server.server_address[1]}/stolen")
            self.end_headers()
            return
        self.send_response(200)
        self.end_headers()
        try:
            if self.mode == "drip":
                for _ in range(100):  # Always inside a socket timeout, never finished.
                    self.wfile.write(b" ")
                    self.wfile.flush()
                    time.sleep(0.1)
            elif self.mode == "garbage":
                self.wfile.write(b"\xff<html>")
            elif self.mode == "other":
                self.wfile.write(json.dumps(dict(schema="board.v1", key="0" * 32, answer=dict(decision="granted"))).encode())
            elif self.mode == "huge":
                self.wfile.write(b"[" * (2 * 1024 * 1024))
        except OSError:
            pass

    do_GET = do_POST


class ClientSafety(Case):
    def hostile(self, mode):
        handler = type("H", (Hostile,), dict(mode=mode, seen=[]))
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return handler, self.client("m5", url=f"http://127.0.0.1:{server.server_address[1]}")

    def test_bad_servers_cost_at_most_two_seconds_and_change_nothing(self):
        for mode in ("drip", "garbage", "other", "huge", "redirect"):
            with self.subTest(mode):
                handler, client = self.hostile(mode)
                began = time.monotonic()
                handle = self.claim(client)
                self.assertIsNone(handle["answer"])
                self.assertIsNone(client.report(handle, "committed", commit=COMMIT))
                self.assertLess(time.monotonic() - began, 2.0)
                self.assertNotIn("/stolen", [path for path, _ in handler.seen])

    def test_unwritable_state_is_harmless(self):
        client = self.client("m5")
        client.state = self.token("m5") / "not-a-directory"
        self.assertIsNone(self.claim(client))
        self.assertIsNone(client.report(None, "committed", commit=COMMIT))

    def test_token_needs_https(self):
        for url in ("http://board.example", "ftp://127.0.0.1", "https://user@board.example", "https://"):
            with self.assertRaises(ValueError):
                self.client("m5", url=url)

    def test_reports_survive_an_outage(self):
        a = self.client("m5")
        answered = self.claim(a)
        port = self.port
        self.stop()
        unasked = self.claim(a, "APP-0003")
        self.assertIsNone(unasked["answer"])
        self.assertIsNone(a.report(answered, "committed", commit=COMMIT))
        self.assertIsNone(a.report(unasked, "committed", commit=COMMIT))
        self.assertEqual(self.client("m5").flush(2), 2)
        self.start(port)
        self.assertEqual(self.client("m5").flush(), 0)
        self.assertEqual(a.send("operations/" + answered["ask"]["key"])["result"], "agree")
        self.assertEqual(a.send("operations/" + unasked["ask"]["key"])["result"], "late")
        self.assertEqual(self.item("APP-0003")["status"], "In Progress")
        self.assertEqual(len(list((a.state / "receipts").glob("*.json"))), 2)

    def test_stale_late_report_cannot_undo_newer_work(self):
        a, b = self.client("m5"), self.client("m4")
        port = self.port
        self.stop()
        late = self.claim(a)
        a.report(late, "committed", commit=COMMIT)
        self.start(port)
        move = b.ask("move", COMMIT, id="APP-0002", deps=[], to="Done", **{"from": "Ready"})
        b.report(move, "committed", commit=COMMIT)
        self.assertEqual(a.flush(), 0)
        self.assertEqual(self.item()["status"], "Done")

    def test_a_refused_report_does_not_block_the_queue(self):
        a = self.client("m5")
        port = self.port
        self.stop()
        bad, good = self.claim(a), self.claim(a, "APP-0003")
        a.report(bad, "committed", commit="not-a-commit")
        a.report(good, "committed", commit=COMMIT)
        self.start(port)
        a.flush()
        self.assertEqual(a.flush(), 0)
        self.assertEqual(self.item("APP-0003")["status"], "In Progress")
        self.assertEqual(len(list((a.state / "refused").glob("*.json"))), 1)


if __name__ == "__main__":
    unittest.main()
