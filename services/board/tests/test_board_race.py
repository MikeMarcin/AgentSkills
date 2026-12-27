"""The race program itself, with three agents on this machine, and the files that expose the service."""
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import unittest

BOARD = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BOARD / "deploy"))
import nas  # noqa: E402


class RaceProgram(unittest.TestCase):
    @unittest.skipUnless(os.name == "posix", "the coordinator runs on macOS or Linux")
    def test_every_step_on_one_machine(self):
        with tempfile.TemporaryDirectory() as temp:
            base, ports = Path(temp).resolve(), []
            for _ in range(3):
                with socket.create_server(("127.0.0.1", 0)) as free:
                    ports.append(free.getsockname()[1])

            def agent(name):
                return dict(name=name, folder=str(base / name),
                            agent=[sys.executable, "-B", str(BOARD / "race/agent.py"), "--folder", str(base / name)])
            settings = base / "settings.json"
            settings.write_text(json.dumps(dict(
                url=f"http://127.0.0.1:{ports[0]}", service_port=ports[0], git_port=ports[1], rebuild_port=ports[2],
                service=agent("service"), machines=[agent(n) for n in ("one", "two", "three")])))
            result = subprocess.run([sys.executable, "-B", str(BOARD / "race/race.py"), str(settings), "run", "--folder", str(base),
                                     "--scale", "0.03"], capture_output=True, text=True, timeout=160)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            (found,) = base.glob("result-*.json")
            evidence = json.loads(found.read_text())
            self.assertEqual(sum(1 for step in evidence.values() if isinstance(step, dict) and step.get("passed")), 10)


class Exposure(unittest.TestCase):
    def test_only_serve_reaches_the_service(self):
        compose = (BOARD / "compose.yaml").read_text()
        self.assertNotRegex(compose, r"(?m)^\s*(ports|expose|privileged):|network_mode: host|0\.0\.0\.0")
        self.assertIn('TS_USERSPACE: "false"', compose)
        serve = json.loads((BOARD / "deploy/serve.json").read_text())
        self.assertEqual((list(serve["TCP"]), list(serve["AllowFunnel"].values())), (["443"], [False]))
        self.assertEqual(compose.count("network_mode: service:tailscale"), 2)
        built = "".join((BOARD / name).read_text() for name in ("Dockerfile", "Dockerfile.dashboard"))
        images = re.findall(r"(?m)^(?:FROM|\s+image:) (\S+)", compose + built)
        self.assertEqual([i for i in images if "@sha256:" not in i], ["shadow-board:local", "shadow-board-dashboard:local"])

    @unittest.skipUnless(os.name == "posix", "runs on the NAS")
    def test_a_race_copy_is_not_a_daily_backup(self):
        self.assertIsNone(nas.newest(["drill.sqlite"]))
        self.assertEqual(nas.newest(["board-2027-01-30.sqlite", "drill.sqlite", "board-2027-01-31.sqlite"]), "board-2027-01-31.sqlite")

    @unittest.skipIf(os.name == "nt", "the drill runs on the NAS")
    def test_an_ordinary_user_can_read_the_answer(self):
        previous = os.umask(0o077)  # as nas.py runs
        try:
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "answer.done"
                nas.answer(path, dict(ok=True))
                self.assertEqual(path.stat().st_mode & 0o777, 0o644)
        finally:
            os.umask(previous)

    def test_a_drill_request_cannot_redirect_the_answer(self):
        with tempfile.TemporaryDirectory() as temp:
            victim, link = Path(temp) / "victim", Path(temp) / "link.done"
            victim.write_text("safe")
            link.symlink_to(victim)
            with self.assertRaises(OSError):
                nas.answer(link, dict(ok=True))
            self.assertEqual(victim.read_text(), "safe")
        for name in ("../x.json", "a.json", "f" * 32 + ".done"):
            self.assertIsNone(nas.REQUEST.fullmatch(name))
        with self.assertRaises(nas.Stop):
            nas.perform("rm -rf /")


if __name__ == "__main__":
    unittest.main()
