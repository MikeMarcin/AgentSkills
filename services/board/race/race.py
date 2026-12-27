"""Race several real machines against one board service, then rebuild it without that service.

Only the synthetic project board-race is used. The settings file names the machines and how
to start agent.py on each; it stays private. See ../deploy/README.md.
"""
import argparse
from collections import Counter
import contextlib
import json
from pathlib import Path
import random
import re
import subprocess
import threading
import time
import uuid

PROJECT, OTHER = "board-race", "board-race-other"
CARDS = 120
RACED = "RACE-0001"  # The client-only races use this card and always give it back.
SPARE = "RACE-0002"
STATUSES = ["Inbox", "Backlog", "Blocked"]
LANES = dict(inbox="00-inbox", backlog="10-backlog", ready="20-ready", in_progress="30-in-progress", parked="40-parked",
             blocked="50-blocked", done="60-done")
NAMES = dict(inbox="Inbox", backlog="Backlog", ready="Ready", in_progress="In Progress", parked="Parked", blocked="Blocked", done="Done")
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ExitOnForwardFailure=yes", "-o", "ConnectTimeout=10"]
TITLE = "Unannounced product name"


class Failed(RuntimeError):
    pass


class Machine:
    def __init__(self, spec):
        self.name, self.spec, self.offset = spec["name"], spec, 0.0
        self.start()

    def start(self):
        self.process = subprocess.Popen(self.spec["agent"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        best = None
        for _ in range(9):
            before = time.time()
            self.facts = self.call("hello")
            took = time.time() - before
            if best is None or took < best:
                best, self.offset = took, self.facts["now"] - (before + took / 2)
        self.facts.pop("now")

    def begin(self, do, **command):
        if "at" in command:
            command["at"] += self.offset
        self.process.stdin.write(json.dumps(dict(command, do=do)) + "\n")
        self.process.stdin.flush()

    def end(self):
        line = self.process.stdout.readline()
        if not line:
            raise Failed(f"{self.name} stopped answering")
        value = json.loads(line)
        if "failed" in value:
            raise Failed(f"{self.name}: {value['failed']}")
        return value

    def call(self, do, **command):
        self.begin(do, **command)
        return self.end()

    def script(self, name, *args, code=0, **options):
        result = self.call("script", name=name, args=list(args), **options)
        if code is not None and result["code"] != code:
            raise Failed(f"{self.name}: {name} {' '.join(args)}: {result['output']}{result['error']}")
        return result

    def cut(self):
        """The machine disappears without a word."""
        self.process.kill()
        self.process.wait()


def together(machines, do, commands):
    """Send first, then collect, so the machines really work at the same time."""
    for machine, command in zip(machines, commands):
        machine.begin(do, **command)
    results, problem = [], None
    for machine in machines:
        try:
            results.append(machine.end())
        except Failed as error:
            results.append(None)
            problem = problem or error
    if problem:
        raise problem
    return results


class LocalDrill:
    """Rehearsals: a separate agent runs the service on this machine's loopback."""

    def __init__(self, spec, port):
        self.host, self.port, self.folder = Machine(spec), port, Path(spec["folder"])

    def admin(self, *args, data=None):
        result = self.host.call("admin", args=list(args), data=data)
        if result["code"]:
            raise Failed(result["output"] + result["error"])
        return result["output"]

    def begin(self, action):
        self.box = []
        self.thread = threading.Thread(target=lambda: self.box.append(self.perform(action)))
        self.thread.start()

    def end(self):
        self.thread.join()
        if not self.box:
            raise Failed("the rehearsal service failed")
        return self.box[0]

    def perform(self, action):
        copy = self.folder / "drill.sqlite"
        if action == "restart":
            time.sleep(random.uniform(0.05, 0.27))
            self.host.call("halt")
            self.host.call("serve", port=self.port)
        elif action == "backup":
            copy.unlink(missing_ok=True)
            self.admin("backup", str(copy))
        elif action == "restore-backup":
            self.host.call("halt")
            self.admin("restore-backup", str(copy))
            self.host.call("serve", port=self.port)
        elif action == "finish-restore":
            return json.loads(self.admin("finish-restore", PROJECT))
        elif action == "revoke":
            self.admin("revoke", "race-revoked")
        return {}


class HostDrill:
    """The deployed service: deploy/nas.py drill acts on requests left in a folder on its host."""

    def __init__(self, ssh, folder):
        self.ssh, self.folder = ssh, folder

    def begin(self, action):
        self.name = uuid.uuid4().hex
        path = f"{self.folder}/{self.name}.json"
        subprocess.run([*self.ssh, f"cat > {path}.new && mv {path}.new {path}"], input=json.dumps(dict(action=action)), text=True, check=True)

    def end(self):
        path = f"{self.folder}/{self.name}"
        result = subprocess.run([*self.ssh, f"n=0; while [ ! -s {path}.done ] && [ $n -lt 240 ]; do sleep 0.5; n=$((n+1)); done; cat {path}.done"],
                                capture_output=True, text=True, timeout=180)
        value = json.loads(result.stdout or '{"ok":false,"error":"the drill did not answer; is it still running?"}')
        if not value["ok"]:
            raise Failed(value["error"])
        return value["result"]


class Race:
    def __init__(self, settings, folder, scale):
        self.settings, self.folder, self.scale = settings, folder, scale
        self.machines = [Machine(spec) for spec in settings["machines"]]
        self.evidence, self.windows, self.lag = {}, [], {}

    def check(self, condition, what):
        if not condition:
            raise Failed(what)

    def rounds(self, count):
        return max(2, int(count * self.scale))

    # Preparation.

    def prepare(self):
        """Give every machine its own token. Only hashes come back."""
        wanted = dict(projects=[PROJECT, OTHER], machines=[])
        for index, machine in enumerate(self.machines):
            machine.call("configure", url=self.settings["url"], project=PROJECT, options=dict(checkpoints="push", save=True))
            made = json.loads(machine.script("board_shadow.py", "token")["output"])
            wanted["machines"].append(dict(name=machine.name, token_sha256=made["token_sha256"], projects=[PROJECT], seed=index == 0))
        for name, project in (("race-outsider", OTHER), ("race-revoked", PROJECT)):
            made = self.machines[0].call("spare_token", name=name)
            wanted["machines"].append(dict(name=name, token_sha256=made["token_sha256"], projects=[project], seed=False))
        return wanted

    def project(self):
        """The synthetic repository, made once. Later runs continue with what is there."""
        remote = self.folder / f"git/{PROJECT}.git"
        fresh = not remote.exists()
        address = f"git://127.0.0.1:{self.settings['git_port']}/{PROJECT}.git"
        if fresh:
            source = self.folder / "source"
            context = source / ".mask/skill-config/implement-rfc"
            context.mkdir(parents=True)
            (context / "project.json").write_text(json.dumps({
                "schema": "implement-rfc.project.v2", "project": PROJECT, "display_name": "Board race", "origin_repo_name": PROJECT,
                "rfc_root": "docs/rfcs", "issue_root": "docs/issues", "next_id": dict(mode="single-file", path="docs/issues/NEXT_ID"),
                "reservations_dir": "docs/issues/_reservations", "allocate_id_command": "issue_board.py allocate", "lanes": LANES,
                "lane_statuses": {lane: NAMES[key] for key, lane in LANES.items()}, "terminal_rfc_status": "Auto-Verified",
                "structure_gate": [], "attended_review_skill": None, "workstreams": {"main": {"branch": "main"}}, "role_addenda": {},
                "bookkeeping": dict(deferring_lanes=["00-inbox", "10-backlog", "50-blocked"], parked_on=["human-review"],
                                    blocked_by_forbidden_prefixes=[], link_roots=["docs"], protected_globs=[], editable_globs=[])}), encoding="utf-8")
            (context / "project.md").write_text("# Synthetic project for board races\n", encoding="utf-8")
            ready = source / "docs/issues/20-ready"
            ready.mkdir(parents=True)
            for number in range(1, CARDS + 1):
                card = f"RACE-{number:04}"
                (ready / f"{card}-card.md").write_text(
                    f'---\nschema: "implement-rfc.card.v1"\nid: "{card}"\ntitle: "{TITLE}"\nstatus: "Ready"\nrfcs: []\ndepends_on: []\n---\n\n# {TITLE}\n',
                    encoding="utf-8")
            (source / "docs/issues/NEXT_ID").write_text(f"RACE-{CARDS + 1:04}\n", encoding="utf-8")
            (source / ".gitattributes").write_text("* text eol=lf\n", encoding="utf-8")
            identity = ["-c", "user.name=race", "-c", "user.email=race@example.invalid"]
            self.git(source, "init", "-q", "-b", "main")
            self.git(source, "add", ".")
            self.git(source, *identity, "commit", "-qm", "Synthetic board")
            self.git(self.folder, "clone", "-q", "--bare", source, remote)
            self.git(remote, "config", "core.logAllRefUpdates", "always")
        self.remote = remote
        stack = contextlib.ExitStack()
        self.opened(stack, ["git", "daemon", "--listen=127.0.0.1", f"--port={self.settings['git_port']}", "--reuseaddr",
                            f"--base-path={remote.parent}", "--export-all", "--enable=receive-pack"])
        for machine in self.machines:
            if machine.spec.get("tunnel"):
                port = self.settings["git_port"]
                self.opened(stack, [*SSH, "-N", "-R", f"{port}:127.0.0.1:{port}", machine.spec["tunnel"]])
        time.sleep(3)
        for machine in self.machines:
            if not machine.call("has_repo")["present"]:
                machine.call("clone", remote=address, name=machine.name)
        if fresh:
            self.machines[0].script("board_shadow.py", "enroll")
        return stack

    @staticmethod
    def opened(stack, command):
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        stack.callback(process.wait)
        stack.callback(process.terminate)

    @staticmethod
    def git(root, *args):
        # Background maintenance would move object files while the next command copies them.
        result = subprocess.run(["git", "-c", "maintenance.auto=false", *map(str, args)], cwd=root, capture_output=True, text=True)
        if result.returncode:
            raise Failed(f"git {args[0]}: {result.stderr.strip()[-500:]}")
        return result.stdout.strip()

    # Races through the client.

    def fire(self, action, fields, sessions=2, lost=()):
        """Every session on every machine asks at the same moment."""
        at = time.time() + 0.25
        slowest = max(self.lag.values(), default=0)
        commands = [dict(at=at, asks=[dict(action=action, fields=fields, session=f"{m.name}-{n}", lost=(m.name, n) in lost,
                                           # The nearest machine would win every round, so it starts later by as much.
                                           wait=(slowest - self.lag.get(m.name, 0)) / 2 + random.uniform(0, 0.01))
                                      for n in range(sessions)]) for m in self.machines]
        results = together(self.machines, "ask", commands)
        flat = [dict(a, machine=m) for m, r in zip(self.machines, results) for a in r["asks"]]
        spans = [(a["sent"] - a["machine"].offset, a["done"] - a["machine"].offset) for a in flat]
        # All were in flight together if the last left before the first came back.
        self.windows.append(max(s for s, _ in spans) < min(d for _, d in spans))
        missing = [a for a in flat if a["answer"] is None]
        if not missing:
            for machine in self.machines:
                took = min(a["done"] - a["sent"] for a in flat if a["machine"] is machine)
                self.lag[machine.name] = 0.7 * self.lag.get(machine.name, took) + 0.3 * took
        for machine in self.machines:
            mine = [a for a in missing if a["machine"] is machine]
            if mine:
                for a, found in zip(mine, machine.call("again", keys=[a["key"] for a in mine])["asks"]):
                    a.update(answer=found["answer"], replayed=found["replayed"])
        return flat, len(missing)

    def one_winner(self, flat, what):
        winners = [a for a in flat if a["answer"]["decision"] == "granted"]
        self.check(len(winners) == 1, f"{what}: {len(winners)} winners")
        return winners[0]

    def settle_round(self, flat, winner, give_back=True):
        for machine in self.machines:
            mine = [a for a in flat if a["machine"] is machine]
            machine.call("report", reports=[dict(key=a["key"], outcome="committed", commit="a" * 40) if a is winner
                                            else dict(key=a["key"], outcome="refused") for a in mine])
        if give_back:
            self.give_back(winner["machine"], RACED)

    def give_back(self, machine, card, session="keeper"):
        done = machine.call("ask", at=0, asks=[dict(action="move", session=session, fields={"id": card, "deps": [], "from": "In Progress", "to": "Ready"})])["asks"][0]
        if done["answer"] is None:
            done.update(machine.call("again", keys=[done["key"]])["asks"][0])
        self.check(done["answer"]["decision"] == "granted", f"giving {card} back was refused: {done['answer']}")
        machine.call("report", reports=[dict(key=done["key"], outcome="committed", commit="a" * 40)])

    def card(self, card=RACED):
        return self.machines[0].call("get", route="items?id=" + card)["body"]["items"][card]

    def claims(self):
        fields, wins, before = {"id": RACED, "deps": [], "from": "Ready"}, Counter(), self.card()["generation"]
        count = self.rounds(60)
        for n in range(count):
            flat, _ = self.fire("claim", fields)
            winner = self.one_winner(flat, f"claim round {n + 1}")
            wins[winner["machine"].name] += 1
            self.settle_round(flat, winner)
        self.check(self.card()["generation"] == before + count, "the service counted another number of claims")
        return dict(rounds=count, racers=2 * len(self.machines), wins=dict(wins))

    def reservations(self):
        count, held = self.rounds(20), []
        for _ in range(count):
            flat, _ = self.fire("reserve", dict(area="RACE", count=3))
            held += flat
        numbers = [i for a in held for i in a["answer"]["ids"]]
        self.check(len(numbers) == count * 6 * len(self.machines), "a reservation came back short")
        self.check(len(numbers) == len(set(numbers)), "a number was given out twice")
        for machine in self.machines:
            machine.call("report", reports=[dict(key=a["key"], outcome="failed", reason="race-over") for a in held if a["machine"] is machine])
        return dict(rounds=count, numbers=len(numbers), repeated=0)

    def lost_replies(self):
        """One machine never hears its answer and asks again. It must learn the same answer."""
        count, won = self.rounds(12), 0
        for n in range(count):
            loser = self.machines[n % len(self.machines)]
            flat, missing = self.fire("claim", {"id": RACED, "deps": [], "from": "Ready"}, lost={(loser.name, 0), (loser.name, 1)})
            self.check(missing >= 2, "the lost replies were not lost")
            winner = self.one_winner(flat, f"lost reply round {n + 1}")
            won += winner["machine"] is loser
            self.settle_round(flat, winner)
        return dict(rounds=count, won_by_the_machine_that_heard_nothing=won)

    def vanished(self):
        """A machine disappears while it holds a claim. Nobody else gets the card; it can come back."""
        for index, machine in enumerate(self.machines):
            held = machine.call("ask", at=0, asks=[dict(action="claim", session="gone", fields={"id": SPARE, "deps": [], "from": "Ready"})])["asks"][0]
            self.check(held["answer"]["decision"] == "granted", "the claim to abandon was refused")
            machine.call("report", reports=[dict(key=held["key"], outcome="committed", commit="a" * 40)])
            machine.cut()
            others = [m for m in self.machines if m is not machine]
            asks = together(others, "ask", [dict(at=time.time() + 0.2, asks=[dict(
                action="claim", session="other", fields={"id": SPARE, "deps": [], "from": "Ready"})]) for _ in others])
            answers = [a["asks"][0]["answer"] for a in asks]
            self.check(all(a and a["reason"] == "already-claimed" for a in answers), f"someone took a held card: {answers}")
            for other, a in zip(others, asks):
                other.call("report", reports=[dict(key=a["asks"][0]["key"], outcome="refused")])
            machine.start()
            self.give_back(machine, SPARE, session="gone")
        return dict(machines=len(self.machines), taken_by_others=0)

    def stale(self):
        """The first owner gave the card back and forgot. Its old plan to finish must be refused."""
        for index, machine in enumerate(self.machines):
            following = self.machines[(index + 1) % len(self.machines)]
            for who in (machine, following):
                held = who.call("ask", at=0, asks=[dict(action="claim", session="turn", fields={"id": SPARE, "deps": [], "from": "Ready"})])["asks"][0]
                who.call("report", reports=[dict(key=held["key"], outcome="committed", commit="a" * 40)])
                if who is machine:
                    self.give_back(who, SPARE, session="turn")
            late = machine.call("ask", at=0, asks=[dict(action="finish", session="turn", fields={
                "id": SPARE, "deps": [], "from": "In Progress", "to": "Done"})])["asks"][0]
            self.check(late["answer"]["reason"] == "held-elsewhere", f"a stale owner was accepted: {late['answer']}")
            machine.call("report", reports=[dict(key=late["key"], outcome="refused")])
            self.give_back(following, SPARE, session="turn")
        return dict(attempts=len(self.machines), accepted=0)

    def restarts(self, drill):
        """The service is killed while questions are in flight."""
        count, cut = self.rounds(8), 0
        for n in range(count):
            hit = 0
            drill.begin("restart")
            for _ in range(3):
                flat, missing = self.fire("claim", {"id": RACED, "deps": [], "from": "Ready"})
                hit += missing
                self.settle_round(flat, self.one_winner(flat, f"restart round {n + 1}"))
            drill.end()
            cut += bool(hit)
        return dict(restarts=count, rounds=3 * count, restarts_that_cut_off_answers=cut)

    def restored(self, drill):
        """Go back to a backup that lacks a claim. The claim must survive through its machine's receipt."""
        owner, rival = self.machines[-1], self.machines[0]
        drill.begin("backup")
        drill.end()
        held = owner.call("ask", at=0, asks=[dict(action="claim", session="after", fields={"id": SPARE, "deps": [], "from": "Ready"})])["asks"][0]
        owner.call("report", reports=[dict(key=held["key"], outcome="committed", commit="a" * 40)])
        drill.begin("restore-backup")
        drill.end()
        self.wait_for_service()
        early = rival.call("ask", at=0, asks=[dict(action="claim", session="eager", fields={"id": SPARE, "deps": [], "from": "Ready"})])["asks"][0]
        self.check(early["answer"] is None, "a service that went back in time answered before it had caught up")
        for machine in self.machines:
            self.check(machine.call("recover")["contradicted"] == 0, "a receipt contradicts the backup")
        drill.begin("finish-restore")
        result = drill.end()
        self.check(result["gaps"] == [], f"operations are missing: {result['gaps']}")
        reply = rival.call("again", keys=[early["key"]])["asks"][0]["answer"]
        self.check(reply["reason"] == "already-claimed", f"the card was given out twice: {reply}")
        rival.call("report", reports=[dict(key=early["key"], outcome="refused")])
        self.after_rebuild(owner)
        return dict(recovered=result["recovered"], claims_ended=result["claims_ended"], gaps=0)

    def after_rebuild(self, owner):
        """Claims from before are over. Their owner takes the claim again, then may finish."""
        old = owner.call("ask", at=0, asks=[dict(action="finish", session="after", fields={
            "id": SPARE, "deps": [], "from": "In Progress", "to": "Done"})])["asks"][0]
        self.check(old["answer"]["reason"] == "old-epoch", f"a claim from before the rebuild was accepted: {old['answer']}")
        owner.call("report", reports=[dict(key=old["key"], outcome="refused")])
        again = owner.call("ask", at=0, asks=[dict(action="move", session="after", fields={
            "id": SPARE, "deps": [], "from": "In Progress", "to": "In Progress"})])["asks"][0]
        self.check(again["answer"]["decision"] == "granted", "the owner could not take its claim again")
        owner.call("report", reports=[dict(key=again["key"], outcome="committed", commit="a" * 40)])
        self.give_back(owner, SPARE, session="after")

    def wait_for_service(self):
        for _ in range(120):
            with contextlib.suppress(Failed):
                self.machines[0].call("get", route="totals")
                return
            time.sleep(0.5)
        raise Failed("the service did not come back")

    # Races through the real commands and Git.

    def commands(self):
        """Every machine runs the real claim in its own clone. Git lets them all; the service must not."""
        ready = sorted(p.split("/")[-1][:9] for p in self.git(self.remote, "ls-tree", "-r", "--name-only", "main").splitlines() if "/20-ready/" in p)
        ready = [c for c in ready if c not in (RACED, SPARE)]
        count, wins, totals = self.rounds(6), Counter(), Counter()
        self.check(len(ready) >= count, "the synthetic project has run out of cards")
        self.follow_main(self.machines)
        aliases = self.aliases()
        for card in ready[:count]:
            before = self.head()
            together(self.machines, "script", [dict(name="issue_board.py", args=["claim", card, "--json"], at=time.time() + 0.3)] * len(self.machines))
            together(self.machines, "synced", [{}] * len(self.machines))
            log = self.log(before)
            asks = [e for e in log if e["kind"] == "ask" and e["body"]["ask"]["action"] == "claim" and e["body"]["ask"]["id"] == card]
            self.check(len(asks) == len(self.machines), f"{len(asks)} machines asked about {card}")
            granted = [aliases[e["machine"]] for e in asks if e["body"]["answer"]["decision"] == "granted"]
            self.check(len(granted) == 1, f"{card}: {len(granted)} winners through the real commands")
            numbers = {e["seq"] for e in asks}
            totals.update(e["body"]["result"] for e in log if e["kind"] == "report" and e["body"]["operation"] in numbers)
            winner = granted[0]
            wins[winner.name] += 1
            self.push(winner)
            accept = winner.call("write", name="acceptance.json", text=json.dumps(dict(approved=True, decision="done", records=[dict(
                criterion="works", outcome="pass", revision="r", evidence=dict(kind="command", detail="race"))])))["path"]
            winner.script("issue_board.py", "finish", card, "--acceptance", accept, "--json")
            self.push(winner)
            self.follow_main([m for m in self.machines if m is not winner])
        for machine in self.machines:
            self.synced(machine)
            machine.call("git_command", args=["pull", "-q", "--rebase", "origin", "main"])
        self.check(totals == {"agree": count, "conflict": count * (len(self.machines) - 1)}, f"unexpected comparison with Git: {dict(totals)}")
        self.check(TITLE not in self.git(self.remote, "log", "-p", "board-state"), "a card title reached the published log")
        return dict(rounds=count, wins=dict(wins), git_conflicts_caught=totals["conflict"])

    @staticmethod
    def follow_main(machines):
        """Drop the claims that lost, in the synthetic clones only."""
        for machine in machines:
            machine.call("git_command", args=["fetch", "-q", "origin"])
            machine.call("git_command", args=["reset", "-q", "--hard", "origin/main"])

    def log(self, after):
        entries = []
        while True:
            page = self.machines[0].call("get", route=f"log?after={after}")["body"]["entries"]
            if not page:
                return entries
            entries += [item["entry"] for item in page]
            after = entries[-1]["seq"]

    def head(self):
        return self.machines[0].call("get", route="items?id=" + RACED)["body"]["seq"]

    def aliases(self):
        """The log names machines only by alias, so let each make one entry to learn its own."""
        before, keys = self.head(), {}
        for machine in self.machines:
            made = machine.call("ask", at=0, asks=[dict(action="reserve", session="who", fields=dict(area="RACE", count=1))])["asks"][0]
            machine.call("report", reports=[dict(key=made["key"], outcome="failed", reason="race-over")])
            keys[made["key"]] = machine
        return {e["machine"]: keys[e["body"]["ask"]["key"]] for e in self.log(before) if e["kind"] == "ask"}

    def push(self, machine):
        for _ in range(10):
            try:
                return machine.call("git_command", args=["push", "-q", "origin", "main"])
            except Failed:
                machine.call("git_command", args=["pull", "-q", "--rebase", "origin", "main"])
        raise Failed("could not push to the synthetic project")

    def synced(self, machine):
        result = machine.call("synced")
        self.check(result.get("problems") == [], f"{machine.name} could not save to Git: {result}")

    # Access.

    def access(self, drill):
        first = self.machines[0]

        def status(project=PROJECT, **token):
            return first.call("get", route="totals", project=project, **token)["status"]
        self.check(status() == 200, "a valid token was refused")
        self.check(status(token="A" * 43) == 401, "an unknown token was accepted")
        self.check(status(token_file="race-outsider.token") == 404, "a token for another project could read this one")
        self.check(status(project=OTHER, token_file="race-outsider.token") == 200, "the other project's own token was refused")
        self.check(status(project=OTHER) == 404, "this project's token could read the other one")
        already = status(token_file="race-revoked.token")
        self.check(already in (200, 401), "unexpected answer for the token to revoke")
        if already == 200:
            drill.begin("revoke")
            drill.end()
        self.check(status(token_file="race-revoked.token") == 401, "a revoked token still works")
        return dict(unknown=401, other_project=404, revoked=401)

    # Losing everything but Git and the machines.

    def rebuild(self, host, source):
        """Rebuild on `host`, which never held the database, from Git and every machine's receipts."""
        port = self.settings["rebuild_port"]
        kept = {k for m in self.machines for k in m.call("kept")["keys"]}
        owner = next(m for m in self.machines if m is not host)
        for machine in self.machines:
            machine.call("fork")
        with contextlib.ExitStack() as stack:
            stack.callback(lambda: [m.call("unfork") for m in self.machines])
            dump = host.call("vacant", name="dump.json")["path"]
            host.script("board_git.py", "dump", "--source", source, "--output", dump)
            restored = json.loads(self.on(host, "restore", dump))["restored"]
            self.on(host, "register", data=json.dumps(self.registration()))
            host.call("serve", port=port)
            stack.callback(lambda: (host.call("halt"), host.call("discard")))
            if host.spec.get("tunnel"):
                self.opened(stack, [*SSH, "-N", "-L", f"{port}:127.0.0.1:{port}", host.spec["tunnel"]])
            time.sleep(2)
            for machine in self.machines:
                if machine is not host and machine.spec.get("tunnel"):
                    self.opened(stack, [*SSH, "-N", "-R", f"{port}:127.0.0.1:{port}", machine.spec["tunnel"]])
            time.sleep(2)
            for machine in self.machines:
                machine.call("configure", url=f"http://127.0.0.1:{port}", project=PROJECT, options=dict(checkpoints="check", save=False))
            early = owner.call("ask", at=0, asks=[dict(action="reserve", session="early", fields=dict(area="RACE", count=1))])["asks"][0]
            self.check(early["answer"] is None, "the rebuilt service answered before it was complete")
            for machine in self.machines:
                self.check(machine.call("recover")["contradicted"] == 0, "a receipt contradicts Git")
            result = json.loads(self.on(host, "finish-restore", PROJECT))
            self.check(result["gaps"] == [], f"operations are missing: {result['gaps']}")
            missing = [k for k in sorted(kept) if owner.call("get", route="operations/" + k)["status"] != 200]
            if source == "checkpoint":  # It holds the board, not the log before it.
                missing = [k for k in missing if k in self.later]
            self.check(not missing, f"{len(missing)} acknowledged operations are gone")
            cards = self.on_main()
            found, names = {}, list(cards)
            for start in range(0, len(names), 50):
                reply = owner.call("get", route="items?" + "&".join("id=" + c for c in names[start:start + 50]))
                found.update(reply["body"]["items"])
            differ = [c for c, status in cards.items() if found[c]["status"] != status and c != SPARE]
            self.check(not differ, f"the rebuilt board differs from Git: {differ}")
            self.check(not [c for c, item in found.items() if item["owner"]], "a claim survived the rebuild")
            fresh = owner.call("again", keys=[early["key"]])["asks"][0]["answer"]["ids"][0]
            self.check(int(fresh[5:]) > max(int(i[5:]) for i in self.promised), "a number was given out again")
            self.after_rebuild(self.holder)
            return dict(host=host.name, from_git=restored, recovered=result["recovered"], acknowledged=len(kept), missing=0,
                        claims_ended=result["claims_ended"], cards_matching_git=len(cards))

    def on(self, host, *args, data=None):
        result = host.call("admin", args=list(args), data=data)
        if result["code"]:
            raise Failed(result["output"] + result["error"])
        return result["output"]

    def on_main(self):
        lanes = {lane: NAMES[key] for key, lane in LANES.items()}
        paths = self.git(self.remote, "ls-tree", "-r", "--name-only", "main", "docs/issues").splitlines()
        return {p.split("/")[-1][:9]: lanes[p.split("/")[-2]] for p in paths if re.search(r"/RACE-\d{4}-[^/]*\.md$", p)}

    def registration(self):
        return json.loads((self.folder / "machines.json").read_text(encoding="utf-8"))

    def rebuilds(self):
        """RFC-ASK-0036-AC07. Leaves the deployed service and its record as they were."""
        host = self.machines[1]
        self.holder = self.machines[-1]
        held = self.holder.call("ask", at=0, asks=[dict(action="claim", session="after", fields={"id": SPARE, "deps": [], "from": "Ready"})])["asks"][0]
        self.holder.call("report", reports=[dict(key=held["key"], outcome="committed", commit="a" * 40)])
        # Promised and not yet used. A number whose reservation was called off may be offered again.
        self.promised = self.machines[0].call("ask", at=0, asks=[dict(action="reserve", session="promise", fields=dict(area="RACE", count=2))])["asks"][0]["answer"]["ids"]
        checkpoint = json.loads(self.git(self.remote, "show", "main:docs/issues/board-checkpoint.json"))
        self.covered = checkpoint["seq"]
        self.later = {k for m in self.machines for k in m.call("kept", after=self.covered)["keys"]}
        first = self.rebuild(host, "board-state")
        tip = self.git(self.remote, "rev-parse", "board-state")
        self.git(self.remote, "update-ref", "-d", "refs/heads/board-state")
        try:
            second = self.rebuild(host, "checkpoint")
        finally:
            self.git(self.remote, "update-ref", "refs/heads/board-state", tip)
        self.give_back(self.holder, SPARE, session="after")
        return dict(from_board_state=first, from_checkpoint=second)

    def run(self, drill, only):
        steps = dict(access=lambda: self.access(drill), claims=self.claims, reservations=self.reservations, lost_replies=self.lost_replies,
                     vanished=self.vanished, stale=self.stale, restarts=lambda: self.restarts(drill), commands=self.commands,
                     restored=lambda: self.restored(drill), rebuilds=self.rebuilds)
        failures = 0
        for name, step in steps.items():
            if only and name not in only:
                continue
            began = time.time()
            try:
                self.evidence[name] = dict(step(), passed=True, seconds=round(time.time() - began, 1))
            except Failed as error:
                failures += 1
                self.evidence[name] = dict(passed=False, problem=str(error)[:3000])
            print(name, json.dumps(self.evidence[name]), flush=True)
        self.evidence["machines"] = [dict(name=m.name, **m.facts) for m in self.machines]
        self.evidence["rounds_with_every_question_in_flight_together"] = f"{sum(self.windows)} of {len(self.windows)}"
        return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("settings", type=Path)
    parser.add_argument("command", choices=("prepare", "run"))
    parser.add_argument("--folder", type=Path, required=True, help="where this machine keeps the synthetic repository and results")
    parser.add_argument("--only", action="append", help="run just this step; may be repeated")
    parser.add_argument("--scale", type=float, default=1.0, help="multiply the number of rounds")
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    settings = json.loads(args.settings.read_text(encoding="utf-8"))
    race = Race(settings, args.folder.resolve(), args.scale)
    local = settings.get("service_port")
    if args.command == "prepare" or (local and not (race.folder / "machines.json").exists()):
        wanted = race.prepare()
        (race.folder / "machines.json").write_text(json.dumps(wanted, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {race.folder / 'machines.json'}. It holds token hashes, not tokens.")
        if args.command == "prepare":
            return 0
    with contextlib.ExitStack() as stack:
        if local:
            drill = LocalDrill(settings["service"], local)
            registered = json.loads(drill.admin("register", data='{"projects":[],"machines":[]}'))
            if not registered["projects"]:
                drill.admin("register", data=json.dumps(race.registration()))
            drill.host.call("serve", port=local)
            stack.callback(drill.host.call, "halt")
            for machine in (m for m in race.machines if m.spec.get("tunnel")):
                race.opened(stack, [*SSH, "-N", "-R", f"{local}:127.0.0.1:{local}", machine.spec["tunnel"]])
        else:
            drill = HostDrill(settings["drill"]["ssh"], settings["drill"]["folder"])
        stack.enter_context(race.project())
        failures = race.run(drill, args.only)
        if not local and not args.only:
            drill.begin("stop")
    (race.folder / f"result-{time.strftime('%Y%m%dT%H%M%S')}.json").write_text(json.dumps(race.evidence, indent=2) + "\n", encoding="utf-8")
    print("FAILED" if failures else "PASSED", flush=True)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
