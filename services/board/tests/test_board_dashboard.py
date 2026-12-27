"""The status page against a real service, and the step that puts it on the NAS."""
import argparse
import contextlib
import io
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import threading
import unittest
from unittest import mock
import urllib.error
import urllib.request

from test_board_race import BOARD, nas
from test_board_service import CARDS, COMMIT, Case

from board_dashboard import __main__ as page
from board_dashboard.summary import HOLD, OPEN, summary
from board_service import rules


class Page(Case):
    def setUp(self):
        super().setUp()
        self.enroll("dashboard", "demo")
        self.now, self.settings = None, dict(
            service=self.url, projects=["demo"], machines={alias: name for alias, name in self.store.aliases().items() if name != "dashboard"},
            window=dict(start="2020-01-01T00:00:00Z", days=3, operations=4, machines=2, answered_percent=75))
        self.site = page.server(self.settings, self.token("dashboard").read_text(), 0)
        self.addCleanup(self.site.server_close)
        self.addCleanup(self.site.shutdown)
        threading.Thread(target=self.site.serve_forever, daemon=True).start()

    def fetch(self, path="/data.json", **options):
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{self.site.server_address[1]}{path}", **options)) as reply:
            return reply.read().decode(), reply.headers

    def read(self):
        self.site.reader.asked = 0
        value = json.loads(self.fetch()[0])
        return value, {c["name"]: c for c in value["checks"]}

    def work(self):
        """One of each: an agreement, a duplicate, a wrong refusal, a late answer and a failed command."""
        a, b = self.client("m5"), self.client("m4")
        first, second = self.claim(a), self.claim(b)
        b.report(second, "committed", commit="b" * 40)
        a.report(first, "committed", commit=COMMIT)
        taken, refused = self.claim(a, "APP-0003"), self.claim(b, "APP-0003")
        b.report(refused, "committed", commit=COMMIT)
        a.report(taken, "failed", reason="index-not-empty")
        port = self.port
        self.stop()
        c = self.client("win")
        c.report(c.ask("move", COMMIT, id="APP-0006", deps=[], to="Ready", **{"from": "Backlog"}), "committed", commit=COMMIT)
        self.start(port)
        self.assertEqual(c.flush(), 0)
        return b.send("operations/" + refused["ask"]["key"])

    def test_numbers_match_the_services_own_report(self):
        value, checks = self.read()
        self.assertEqual((checks["Operations"]["value"], checks["Answered in time"]["value"], value["state"]), (0, None, "waiting"))
        self.work()
        totals = self.client("m5").send("totals")
        value, checks = self.read()
        found = {}
        for row in value["recent"]:
            found[row["result"]] = found.get(row["result"], 0) + 1
        self.assertEqual(found, totals["totals"])
        self.assertEqual(found, {"agree": 1, "conflict": 1, "wrong-refusal": 1, "late": 1, "void": 1})
        self.assertEqual(checks["Operations"]["value"], totals["operations"] - 1, "the failed command is not work")
        self.assertEqual((checks["Machines"]["value"], totals["machines"]), (3, 3))
        self.assertEqual((checks["Answered in time"]["value"], checks["Answered in time"]["state"]), (75, "met"))
        still_open = self.client("m5").send("open")["open"]
        self.assertEqual({r["number"] for r in value["attention"]}, {str(r["seq"]) for r in still_open})
        cards = {w["card"]: w for w in value["working"]}
        self.assertEqual(set(cards), {"APP-0002", "APP-0003", "APP-0004"})
        for card in cards:
            item = self.item(card)
            owner = item["owner"] and item["owner"]["machine"]
            self.assertEqual((item["status"], cards[card]["machine"]), ("In Progress", owner))
        self.assertEqual(cards["APP-0003"]["machine"], "m4")
        self.assertIsNone(cards["APP-0004"]["since"], "the service was not there when it was claimed")
        self.assertEqual(sum(value["projects"][0]["lanes"].values()), len(CARDS) + 1, "one card was new to the service")
        self.assertEqual(sum(s["counts"]["demo"] for s in value["chart"]["steps"]), 4)

    def test_only_a_confirmed_mistake_fails_the_window(self):
        refused = self.work()["seq"]
        value, checks = self.read()
        self.assertEqual((value["state"], checks["Wrong refusals"]["state"]), ("review", "review"))
        for result, expected in (("void", "met"), ("wrong-refusal", "failed")):
            with self.subTest(result):
                self.client("m5").send("settle", dict(seq=refused, result=result, reason="checked"))
                value, checks = self.read()
                self.assertEqual((checks["Wrong refusals"]["state"], str(refused) in {r["number"] for r in value["attention"]}), (expected, False))
        self.assertEqual(value["state"], "failed")

    def test_time(self):
        self.assertEqual(set(OPEN), {*rules.OPEN, "unreported"})
        self.assertEqual(HOLD, rules.HOLD_SECONDS * 1000)
        self.claim(self.client("m5"))
        (row,) = self.read()[0]["recent"]
        self.assertEqual((row["result"], row["counted"]), ("waiting", False))
        records = [self.site.reader.records["demo"]]

        def view(start, now):
            self.settings["window"]["start"] = start
            return summary(self.settings, records, {"demo": {}}, now)
        later = view("2020-01-01T00:00:00Z", row["at"] + HOLD)
        self.assertEqual([r["result"] for r in later["attention"]], ["unreported"])
        before = view("2099-01-01T00:00:00Z", row["at"] + HOLD)
        self.assertEqual((before["checks"][0]["value"], before["checks"][1]["value"], len(before["recent"])), (0, 0, 1))

    def test_an_outage_keeps_the_last_numbers_and_says_so(self):
        self.work()
        before, _ = self.read()
        port = self.port
        self.stop()
        after, _ = self.read()
        self.assertEqual(after.pop("problem"), "The service is not answering.")
        self.assertEqual(after, {k: v for k, v in before.items() if k != "problem"})
        self.start(port)
        self.assertIsNone(self.read()[0]["problem"])
        self.store.revoke("dashboard")
        self.assertEqual(self.read()[0]["problem"], "The service refused this page's token.")

    def test_a_service_that_went_back_is_read_again_from_the_start(self):
        copy = self.base / "copy.sqlite"
        self.admin("backup", copy)
        self.work()
        self.assertEqual(self.read()[1]["Operations"]["value"], 4)
        port = self.port
        self.stop()
        self.admin("restore-backup", copy)
        self.start(port)
        value, checks = self.read()
        self.assertEqual((checks["Operations"]["value"], value["problem"]), (0, None))

    def test_it_can_only_be_read(self):
        self.assertEqual(self.site.server_address[0], "127.0.0.1")
        before = self.client("m5").send("log?after=0")
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            for path in ("/", "/data.json", "/v1/projects/demo/ask"):
                with self.subTest(method + path), self.assertRaises(urllib.error.HTTPError) as caught:
                    self.fetch(path, method=method, data=b"{}")
                caught.exception.close()
                self.assertEqual(caught.exception.code, 501)
        for path in ("/token", "/settings.json", "/../token", "/v1/projects/demo/log"):
            with self.subTest(path), self.assertRaises(urllib.error.HTTPError) as caught:
                self.fetch(path)
            caught.exception.close()
        text, headers = self.fetch("/")
        everything = text + self.fetch()[0]
        self.assertNotIn(self.token("dashboard").read_text(), everything)
        self.assertEqual(self.client("m5").send("log?after=0"), before)
        self.assertNotIn("unsafe", headers["Content-Security-Policy"])
        self.assertEqual(headers["Content-Security-Policy"].count("sha256-"), 2)
        self.assertEqual(set(re.findall(r"https?://[^\"' ]+", text)), {"http://www.w3.org/2000/svg"}, "it loads nothing from elsewhere")
        self.assertNotRegex(text, r"innerHTML|insertAdjacent|\sstyle=")


@unittest.skipUnless(os.name == "posix", "runs on the NAS")
class Deploying(unittest.TestCase):
    def deploy(self, root, live):
        calls = []

        def compose(*args, **options):
            calls.append(args)
            if "register" in args:
                self.wanted = json.loads(options["data"])
                out = dict(machines={"m5": dict(projects=["demo"]), "racer": dict(projects=["race"]), "dashboard": dict(projects=["demo"])})
            elif "aliases" in args:
                out = dict(aa="m5", bb="racer", cc="dashboard")
            elif "--set-path=/status" in args:
                live["/status"] = args[-1]
                out = {}
            else:
                out = dict(Web={"board:443": dict(Handlers={k: dict(Proxy=v) for k, v in live.items()})})
            return mock.Mock(returncode=0, stdout=json.dumps(out))
        given = root / "given.json"
        given.write_text(json.dumps(dict(projects=["demo"], window={})))
        shown = io.StringIO()
        with mock.patch.multiple(nas, ROOT=root, ENV=root / ".env", compose=compose, status=lambda args: None), \
                mock.patch.object(os, "geteuid", lambda: 501), contextlib.redirect_stdout(shown):
            nas.dashboard(argparse.Namespace(settings=given))
        return calls, shown.getvalue()

    def test_the_page_is_added_without_touching_the_service(self):
        with tempfile.TemporaryDirectory() as temp:
            root, live = Path(temp), {"/": nas.HANDLERS["/"]}
            (root / ".env").write_text("TS_EXTRA_ARGS=--advertise-tags=tag:x\n")
            calls, shown = self.deploy(root, live)
            self.assertEqual(live, nas.HANDLERS)
            token = (root / "dashboard/token").read_text()
            self.assertNotIn(token, shown + repr(calls) + json.dumps(self.wanted))
            self.assertNotIn("seed", self.wanted["machines"][0])
            settings = json.loads((root / "dashboard/settings.json").read_text())
            self.assertEqual((settings["machines"], settings["service"]), ({"aa": "m5"}, nas.HANDLERS["/"]))
            self.assertEqual([stat.S_IMODE((root / "dashboard" / n).stat().st_mode) for n in ("", "token", "settings.json")], [0o700, 0o600, 0o600])
            self.assertEqual((root / ".env").read_text(), "COMPOSE_PROFILES=dashboard\nTS_EXTRA_ARGS=--advertise-tags=tag:x\n")
            self.assertEqual([c for c in calls if c[0] != "exec"], [
                ("rm", "-s", "-f", "dashboard"), ("up", "-d", "--build", "--no-recreate", "dashboard")])
            again, _ = self.deploy(root, live)
            self.assertEqual((root / "dashboard/token").read_text(), token)
            self.assertFalse([c for c in again if "--set-path=/status" in c])


class Files(unittest.TestCase):
    def test_the_node_serves_what_the_script_expects(self):
        self.assertEqual(nas.handlers(json.loads((BOARD / "deploy/serve.json").read_text())), nas.HANDLERS)
        self.assertIn(f"--uid {nas.PAGE_USER} ", (BOARD / "Dockerfile.dashboard").read_text())


if __name__ == "__main__":
    unittest.main()
