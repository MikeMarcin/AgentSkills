"""Keep the board service's state in the project's own Git repository.

`board-state` is a branch holding every operation and one file per card. A checkpoint is
one file on the main branch holding the whole board. Whichever machine acts next writes
both. Commits are computed only from the operation log, so two machines writing the same
operations make the same commit. Nothing here forces a push, or touches the working tree,
the index, local branches or remote-tracking branches.
"""
import argparse
import copy
from datetime import datetime, timezone
import fnmatch
import functools
import hashlib
import json
import os
from pathlib import Path
import random
import re
import subprocess
import tempfile
import time
import urllib.error
import uuid

import board_client
import board_model as board
import issue_board
import project_config

BRANCH = "board-state"
WHO = "Board <board@localhost>"
GENESIS = "0" * 64
LOG_BYTES = 64 * 1024
ATTEMPTS = 30
ID = re.compile(r"(?<![A-Z])([A-Z]{2,8})-(\d{4})(?!\d)")
README = b"""# Board state

Written by the board tools from the board service's operation log. Do not edit it.
`cards/` holds the last known state of each card, `log/` every operation in order.
"""


class Problem(ValueError):
    """Something a person has to look at. Nothing was forced or overwritten."""

    def __init__(self, summary, details=()):
        self.details = list(details)
        super().__init__(summary)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def link(chain, entry):
    return hashlib.sha256((chain + encode(entry)).encode()).hexdigest()


def day(milliseconds):
    return datetime.fromtimestamp(milliseconds / 1000, timezone.utc).date()


def stop(process):
    """End Git and what it started. A helper left behind would hold the pipes, and its caller, forever."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    process.kill()
    try:
        process.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        pass  # Its pipes are abandoned, not waited for.


class Repo:
    """Git plumbing against one repository and one remote."""

    def __init__(self, root, remote="origin"):
        self.root, self.remote = Path(root).resolve(), remote
        # Commits never change. Reading each once keeps the time between looking and pushing short.
        self.ancestors = functools.lru_cache(maxsize=4)(self.ancestors)

    def run(self, *args, data=None, timeout=120):
        # Hooks stay on: they are the owner's rules for what may leave this machine.
        command = ["git", "-C", str(self.root), "-c", "gc.auto=0", "-c", "maintenance.auto=false", *args]
        process = subprocess.Popen(command, env=dict(project_config.git_environment(), GIT_TERMINAL_PROMPT="0"),
                                   stdin=subprocess.DEVNULL if data is None else subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            output, error = process.communicate(data, timeout)
        except BaseException:
            stop(process)
            raise
        return subprocess.CompletedProcess(command, process.returncode, output, error)

    def git(self, *args, data=None, timeout=120):
        result = self.run(*args, data=data, timeout=timeout)
        if result.returncode:
            raise Problem(f"git {args[0]} failed", [result.stderr.decode("utf-8", "replace").strip()[-400:]])
        return result.stdout

    def heads(self):
        """Every branch on the remote, read from the remote."""
        rows = self.git("ls-remote", "--heads", self.remote).decode().splitlines()
        return {name.removeprefix("refs/heads/"): commit for commit, name in (r.split("\t", 1) for r in rows)}

    def has(self, commit):
        return self.run("cat-file", "-e", commit + "^{commit}").returncode == 0

    def fetch(self, *commits):
        """Bring in objects only. Moving origin/* could change what other board commands see."""
        wanted = [c for c in dict.fromkeys(commits) if c and not self.has(c)]
        if wanted:
            self.git("fetch", "--quiet", "--no-tags", "--no-write-fetch-head", "--no-recurse-submodules",
                     "--refmap=", self.remote, *wanted, timeout=600)

    def remember(self, name, commit):
        """Private refs keep the last copy for reading offline. Losing this race is harmless."""
        self.run("update-ref", f"refs/board/{name}", commit)

    def recall(self, name):
        result = self.run("rev-parse", "--verify", "--quiet", f"refs/board/{name}")
        return result.stdout.decode().strip() if result.returncode == 0 else None

    def files(self, commit, *paths):
        """Return {path: blob id} below the given paths."""
        rows = self.git("ls-tree", "-r", "-z", "--full-tree", commit, "--", *paths).decode("utf-8", "surrogateescape")
        found = {}
        for row in filter(None, rows.split("\0")):
            meta, path = row.split("\t", 1)
            mode, kind, blob = meta.split()
            if kind == "blob" and mode != "120000":
                found[path] = blob
        return found

    def read(self, names):
        """Contents of many objects in one process. Missing ones are None."""
        names = list(names)
        if not names:
            return []
        out = self.git("cat-file", "--batch", data="".join(n + "\n" for n in names).encode("utf-8", "surrogateescape"))
        values, at = [], 0
        for _ in names:
            end = out.index(b"\n", at)
            header, at = out[at:end], end + 1
            if header.endswith(b" missing"):
                values.append(None)
                continue
            size = int(header.rsplit(b" ", 1)[1])
            values.append(out[at:at + size])
            at += size + 1
        return values

    def ancestors(self, commit):
        return set(self.git("rev-list", commit).decode().split())

    def commit(self, parent, steps):
        """Create commits from (message, seconds, {path: bytes or None}, clear) and return the last."""
        ref = f"refs/board/new-{uuid.uuid4().hex}"
        out = []
        for number, (message, seconds, files, clear) in enumerate(steps):
            text = message.encode()
            out.append(f"commit {ref}\nauthor {WHO} {seconds} +0000\ncommitter {WHO} {seconds} +0000\n"
                       f"data {len(text)}\n".encode() + text + b"\n")
            if number == 0 and parent:
                out.append(f"from {parent}\n".encode())
            if clear:
                out.append(b"deleteall\n")
            for path, data in sorted(files.items(), key=lambda f: (f[1] is not None, f[0])):
                name = '"' + path.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
                name = name.encode("utf-8", "surrogateescape")
                out.append(b"D " + name + b"\n" if data is None else
                           b"M 100644 inline " + name + f"\ndata {len(data)}\n".encode() + data + b"\n")
        self.git("fast-import", "--quiet", "--date-format=raw", "--done", data=b"".join(out) + b"done\n", timeout=600)
        made = self.git("rev-parse", ref).decode().strip()
        self.git("update-ref", "-d", ref)
        return made

    def push(self, commit, branch, before):
        """Fast-forward only. False means the branch moved first; other failures raise."""
        # Pushing to the address rather than the name leaves origin/* alone.
        address = self.git("remote", "get-url", "--push", self.remote).decode().strip()
        result = self.run("push", "--quiet", "--no-follow-tags", address, f"{commit}:refs/heads/{branch}", timeout=600)
        if result.returncode == 0:
            return True
        now = self.heads().get(branch)
        if now == commit:
            return True  # Another machine pushed this very commit.
        if now != before or b"fetch first" in result.stderr or b"non-fast-forward" in result.stderr \
                or b"cannot lock ref" in result.stderr:
            return False
        raise Problem(f"could not push {branch}", [result.stderr.decode("utf-8", "replace").strip()[-400:]])


class State:
    """The contents of board-state, folded one log entry at a time."""

    def __init__(self, head=None, log=b""):
        self.head = head or dict(schema="board-state.v1", project=None, epoch=None, seq=0, chain=GENESIS, at=0,
                                 baseline=None, deferring=[], reconciled=None, next={}, log=None)
        self.log = log

    def add(self, project, item):
        """Apply one entry. Return the files it changes."""
        entry, head = item["entry"], self.head
        first = head["seq"] == 0
        # A log rebuilt from a checkpoint starts at that checkpoint's number.
        if not (first and entry["kind"] == "base") and (
                entry["seq"] != head["seq"] + 1 or link(head["chain"], entry) != item["chain"]):
            raise Problem(f"the service's log is damaged at operation {entry['seq']}")
        body, effect = entry["body"], entry["effect"]
        head.update(project=project, seq=entry["seq"], chain=item["chain"], at=entry["at"])
        for key in ("epoch", "baseline", "deferring"):
            if entry["kind"] in ("seed", "base", "restore") and key in body:
                head[key] = body[key]
        if entry["kind"] in ("seed", "base", "reconcile"):
            head["reconciled"] = body["commit"]
        for area, number in effect.get("next", {}).items():
            head["next"][area] = max(number, head["next"].get(area, 1))
        if head["log"] is None or len(self.log) >= LOG_BYTES:
            head["log"], self.log = f"log/{entry['seq']:08}.jsonl", b""
        self.log += encode(item).encode() + b"\n"
        files = {"board.json": (json.dumps(head, indent=1, sort_keys=True) + "\n").encode(), head["log"]: self.log}
        if first:
            files["README.md"] = README
        for card in effect.get("items", []):
            files[card_file(card["id"])] = (encode(dict(card, at=entry["at"])) + "\n").encode()
        return files


def card_file(card):
    return f"cards/{card.rsplit('-', 1)[0]}/{card}.json"


class Board:
    """Saves, checkpoints, reads and exports one project's board."""

    def __init__(self, repo, config, client=None):
        self.repo, self.config, self.client = repo, config, client
        self.main = config["workstreams"]["main"]["branch"]
        self.path = config["issue_root"] + "/board-checkpoint.json"
        self.cards = functools.lru_cache(maxsize=4)(self.cards)
        self.parsed = functools.lru_cache(maxsize=4)(self.parse_head)
        self.items = functools.lru_cache(maxsize=2)(self.read_items)

    # The board-state branch.

    def head(self, commit):
        """The branch's own summary, or None if the last commit is not one of ours."""
        return copy.deepcopy(self.parsed(commit))

    def parse_head(self, commit):
        raw, text = self.repo.read([commit, commit + ":board.json"])
        try:
            head = json.loads(text)
            when, title = head["at"] // 1000, f"Board operation {head['seq']}"
            signed = f"\nauthor {WHO} {when} +0000\ncommitter {WHO} {when} +0000\n\n{title}".encode()
            log = self.repo.read([f"{commit}:{head['log']}"])[0]
            if head["schema"] != "board-state.v1" or not raw.rstrip(b"\n").endswith(signed):
                return None
            last = json.loads(log.splitlines()[-1])
            return State(head, log) if last["chain"] == head["chain"] and last["entry"]["seq"] == head["seq"] else None
        except (TypeError, ValueError, KeyError, AttributeError, IndexError):
            return None

    def pull(self, seq, chain):
        """Operations the service has after this point, checked against it."""
        entries = []
        while True:
            page = self.client.send(f"log?after={seq + len(entries) if not entries else entries[-1]['entry']['seq']}", timeout=30)
            if not entries and page["chain_after"] != chain:
                raise Problem("the board service is behind Git and must be rebuilt" if page["chain_after"] is None
                              else "Git and the board service hold different histories")
            entries += page["entries"]
            if not page["entries"] or entries[-1]["entry"]["seq"] >= page["seq"]:
                return page["project"], entries

    def note(self, state):
        try:
            self.client.send("saved", dict(seq=state.head["seq"], chain=state.head["chain"]))
        except (OSError, ValueError):
            pass  # Only the waiting-time warning depends on it.

    def save(self):
        """Push every operation Git does not hold yet. Return the commit that holds them all."""
        for attempt in range(ATTEMPTS):
            tip = self.repo.heads().get(BRANCH)
            self.repo.fetch(tip)
            state = self.head(tip) if tip else State()
            repair = state is None
            state = state or State()
            project, entries = self.pull(state.head["seq"], state.head["chain"])
            if state.head["project"] not in (None, project):
                raise Problem("board-state belongs to another project")
            if not entries:
                if tip and not repair:
                    self.repo.remember("state", tip)
                    self.note(state)
                return dict(commit=tip, seq=state.head["seq"], saved=0)
            steps = [(f"Board operation {e['entry']['seq']}", e["entry"]["at"] // 1000, state.add(project, e), False)
                     for e in entries]
            if repair:
                # Put the whole record back on top of whatever is there.
                files = {}
                for step in steps:
                    files.update(step[2])
                steps = [(*steps[-1][:2], files, True)]
            commit = self.repo.commit(tip, steps)
            if self.repo.push(commit, BRANCH, tip):
                self.repo.remember("state", commit)
                self.note(state)
                return dict(commit=commit, seq=state.head["seq"], saved=len(entries), repaired=repair)
            time.sleep(random.uniform(0, 0.1 * (attempt + 1)))
        raise Problem("board-state kept moving; the next board action will try again")

    def snapshot(self, commit):
        """The whole board at one operation number."""
        state = self.head(commit)
        if state is None:
            raise Problem("board-state is damaged")
        return state.head, copy.deepcopy(self.items(commit))

    def read_items(self, commit):
        cards = [json.loads(raw) for raw in self.repo.read(self.repo.files(commit, "cards").values())]
        return sorted(cards, key=lambda c: c["id"])

    # What the main branch says.

    def cards(self, commit):
        """Return {id: (path, blob, front matter)} for the ordinary board at a commit."""
        root = self.config["issue_root"]
        lanes = tuple(f"{root}/{lane}/" for lane in project_config.lane_names(self.config))
        files = {p: b for p, b in self.repo.files(commit, root).items()
                 if p.endswith(".md") and p.startswith(lanes) and p.count("/") == root.count("/") + 2}
        found = {}
        for (path, blob), raw in zip(files.items(), self.repo.read(files.values())):
            try:
                matter = board.parse_matter(raw, Path(path))
                found[matter.values["id"]] = (path, blob, matter)
            except (board.BoardError, KeyError):
                continue  # Then a checkpoint citing it is refused, which is the right outcome.
        return found

    def finished_rfcs(self, commit):
        files = [b for p, b in self.repo.files(commit, self.config["rfc_root"]).items()
                 if re.fullmatch(r"RFC-[A-Z-]+-\d{4}-.*\.md", p.rsplit("/", 1)[1])]
        found = set()
        for raw in self.repo.read(files):
            try:
                values = board.parse_matter(raw, Path("rfc")).values
            except board.BoardError:
                continue
            if values.get("status") == self.config["terminal_rfc_status"]:
                found.add(values.get("id"))
        return found

    def landed(self, old, new):
        """What a move of the main branch finished: an RFC, or a card that belongs to none."""
        if old == new:
            return []

        def alone(commit):
            return {i for i, (_, _, m) in self.cards(commit).items() if m.values["status"] == "Done" and not m.values.get("rfcs")}
        return sorted((alone(new) - alone(old)) | (self.finished_rfcs(new) - self.finished_rfcs(old)))

    # Checkpoints.

    def build(self, state_commit, base, heads):
        """State what the board holds and where main proves it. check() decides if that is true."""
        head, items = self.snapshot(state_commit)
        cards, history = self.cards(base), self.repo.ancestors(base)
        unmerged = []
        for item in items:
            path, blob, matter = cards.get(item["id"], (None, None, None))
            agrees = matter is not None and matter.values["status"] == item["status"]
            # A move that nobody has committed has no commit to cite. Baseline cards never do.
            merged = item["version"] == 1 if item["commit"] is None else item["commit"] in history
            if item["status"] == "Done" and agrees:
                # After a squash or rebase the reported commit is gone. Cite the one main has.
                landing = item["commit"] if merged else \
                    self.repo.git("log", "-1", "--format=%H", base, "--", path).decode().strip()
                item.update(content=blob, landing=landing)
            elif not merged and not agrees:
                unmerged.append(item)
            elif item["status"] == "Done":
                item.update(content=None, landing=item["commit"])
        if unmerged:
            branches = self.branches({i["commit"] for i in unmerged} - {None}, base, heads)
            for item in list(unmerged):
                if item["status"] == "Done" and item["commit"] not in branches:
                    unmerged.remove(item)
                    item.update(content=None, landing=item["commit"])
        return dict(
            schema="board-checkpoint.v1", project=head["project"], epoch=head["epoch"], seq=head["seq"],
            chain=head["chain"], at=head["at"], baseline=head["baseline"], deferring=head["deferring"], reconciled=head["reconciled"], next=head["next"],
            state_commit=state_commit, base=base, items=items,
            unmerged=[dict(id=i["id"], commit=i["commit"], branch=branches.get(i["commit"])) for i in unmerged])

    def branches(self, commits, base, heads):
        """Which pushed branch holds each commit. Unpushed work is never looked for."""
        others = {n: c for n, c in heads.items() if n not in (BRANCH, self.main)}
        self.repo.fetch(*others.values())
        found = {}
        for name, tip in sorted(others.items()):
            for commit in commits.intersection(self.repo.git("rev-list", tip, "--not", base).decode().split()):
                found.setdefault(commit, name)
        return found

    def check(self, checkpoint, base):
        """Every reason this checkpoint does not match the main commit it builds on."""
        problems = []
        if checkpoint.get("schema") != "board-checkpoint.v1" or checkpoint["base"] != base:
            return ["not a checkpoint of this commit"]
        if self.repo.has(checkpoint["state_commit"]):
            state = self.head(checkpoint["state_commit"])
            if state is None or any(state.head[k] != checkpoint[k] for k in ("project", "epoch", "seq", "chain")):
                problems.append("board-state: does not match the named commit")
        cards, history = self.cards(base), self.repo.ancestors(base)
        unmerged = {u["id"] for u in checkpoint["unmerged"]}
        for item in checkpoint["items"]:
            area, number = item["id"].rsplit("-", 1)
            if checkpoint["next"].get(area, 0) <= int(number):
                problems.append(f"{item['id']}: number could be given out again")
            if item["status"] != "Done" or item["id"] in unmerged:
                continue
            card = cards.get(item["id"])
            if card is None:
                problems.append(f"{item['id']}: card missing from {self.main}")
            elif card[2].values["status"] != "Done" or card[1] != item["content"]:
                problems.append(f"{item['id']}: card on {self.main} is different")
            if item["landing"] and item["landing"] not in history:
                problems.append(f"{item['id']}: landing missing from {self.main}")
        return problems

    def render(self, checkpoint):
        """One line per card, so a diff shows which cards changed."""
        head = json.dumps({k: v for k, v in checkpoint.items() if k != "items"}, indent=1, sort_keys=True)
        rows = ",\n".join("  " + encode(i) for i in checkpoint["items"])
        return (head[:-2] + ',\n "items": [\n' + rows + "\n ]\n}\n").encode()

    def last_checkpoint(self, commit):
        raw = self.repo.read([f"{commit}:{self.path}"])[0]
        try:
            return raw and json.loads(raw)
        except ValueError:
            return None

    def make(self, state_commit, base, heads):
        """A checked checkpoint commit on top of `base`."""
        checkpoint = self.build(state_commit, base, heads)
        problems = self.check(checkpoint, base)
        if problems:
            raise Problem("checkpoint refused; the previous one stays", problems)
        seconds = max(checkpoint["at"] // 1000, int(self.repo.git("log", "-1", "--format=%ct", base)))
        commit = self.repo.commit(base, [(f"Board checkpoint {checkpoint['seq']}", seconds,
                                          {self.path: self.render(checkpoint)}, False)])
        return checkpoint, commit

    def record(self, **value):
        if self.client:
            board_client.save(self.client.state / "checkpoint.json", value)

    def checked(self):
        """During the shadow period checkpoints are not pushed, so the last good check is kept here."""
        try:
            return json.loads((self.client.state / "checkpoint.json").read_text(encoding="utf-8")).get("checked")
        except (AttributeError, OSError, ValueError):
            return None

    def due(self, last, head, base):
        if last is None:
            return "first"
        if head["seq"] <= last["seq"]:
            return None
        if self.landed(last["base"], base):
            return "landing"
        return "daily" if day(head["at"]) > day(last["at"]) else None

    def checkpoint(self, state_commit, *, push=False, requested=False):
        """Write a checkpoint on main if one is due. Without `push`, build and check it only."""
        self.snapshot(state_commit)  # Read what cannot change before looking at main.
        for attempt in range(ATTEMPTS):
            heads = self.repo.heads()
            base = heads[self.main]
            self.repo.fetch(base)
            self.repo.remember("main", base)
            last = self.last_checkpoint(base) or (None if push else self.checked())
            head = self.head(state_commit).head
            reason = "requested" if requested and not (last and head["seq"] <= last["seq"]) else self.due(last, head, base)
            if reason is None:
                return dict(result="not-due")
            try:
                checkpoint, commit = self.make(state_commit, base, heads)
            except Problem as error:
                self.record(checked=self.checked(), problems=error.details)
                raise
            summary = {k: checkpoint[k] for k in ("seq", "at", "base")}
            if not push or self.repo.push(commit, self.main, base):
                self.record(checked=summary, problems=[])
                if push:
                    self.repo.remember("main", commit)
                    self.prune(checkpoint)
                return dict(result="pushed" if push else "checked", reason=reason, commit=commit, seq=head["seq"],
                            unmerged=checkpoint["unmerged"])
            time.sleep(random.uniform(0, 0.05 * (attempt + 1)))
        raise Problem("main kept moving; the previous checkpoint stays")

    def land(self, commit, *, push=False):
        """Send finished work to main together with the checkpoint that includes it.

        The work goes out even if the checkpoint is refused: board trouble never blocks code."""
        commit = self.repo.git("rev-parse", "--verify", commit + "^{commit}").decode().strip()
        heads = self.repo.heads()
        base = heads[self.main]
        self.repo.fetch(base)
        if base not in self.repo.ancestors(commit):
            raise Problem("main has moved; integrate it first")
        result, target = dict(landed=self.landed(base, commit), checkpoint=None), commit
        checkpoint = None
        if result["landed"]:
            try:
                checkpoint, target = self.make(self.save()["commit"], commit, heads)
                result["checkpoint"] = checkpoint["seq"]
            except (Problem, OSError, ValueError, subprocess.SubprocessError) as error:
                result.update(problem=str(error), details=getattr(error, "details", []))
                self.record(checked=self.checked(), problems=[str(error), *result["details"]])
        if push:
            if not self.repo.push(target, self.main, base):
                raise Problem("main has moved; integrate it first")
            if checkpoint:
                self.repo.remember("main", target)
                self.prune(checkpoint)
        if checkpoint:
            self.record(checked={k: checkpoint[k] for k in ("seq", "at", "base")}, problems=[])
        return dict(result, commit=target, pushed=push)

    def prune(self, checkpoint):
        """Drop receipts that both the log in Git and a checkpoint on main now cover."""
        if not self.client:
            return
        held = {e["chain"] for e in self.log(checkpoint["state_commit"])}
        for path, entries in self.client.kept().items():
            if path.parent.name == "receipts" and entries and all(e["chain"] in held for e in entries):
                board_client.insist(lambda: path.unlink(missing_ok=True))

    # Reading without the service.

    def log(self, commit):
        files = self.repo.files(commit, "log")
        return [json.loads(line) for raw in self.repo.read(files[p] for p in sorted(files)) for line in raw.splitlines()]

    def refresh(self):
        """Read the remote if it answers. Otherwise use the last copy on this machine."""
        try:
            heads = self.repo.heads()
            self.repo.fetch(heads.get(BRANCH), heads.get(self.main))
            for name, branch in (("state", BRANCH), ("main", self.main)):
                if branch in heads:
                    self.repo.remember(name, heads[branch])
            return heads.get(BRANCH), heads.get(self.main), True
        except (Problem, subprocess.SubprocessError):
            return self.repo.recall("state"), self.repo.recall("main"), False

    def last_known(self):
        """The newest board Git has, from board-state or else the checkpoint on main."""
        state, main, online = self.refresh()
        if state and self.head(state):
            head, items = self.snapshot(state)
            return head, items, main, dict(source=BRANCH, online=online)
        checkpoint = main and self.last_checkpoint(main)
        if not checkpoint:
            raise Problem("Git holds no board state for this project")
        return checkpoint, checkpoint["items"], main, dict(source="checkpoint", online=online)

    def status(self, now=None):
        head, items, _, origin = self.last_known()
        now = (now or time.time()) * 1000

        def age(at):
            return max(0, int(now - at) // 1000)
        return dict(origin, schema="board-status.v1", project=head["project"], seq=head["seq"], age_seconds=age(head["at"]),
                    cards=[dict(id=i["id"], status=i["status"], owner=i["owner"], age_seconds=age(i["at"])) for i in items])

    def floors(self, heads):
        """The first number of each area that no pushed branch has ever mentioned."""
        tips = [c for n, c in heads.items() if n != BRANCH]
        self.repo.fetch(*tips)
        counter, next_number, counters = self.config["next_id"]["path"], {}, set()
        for tip in tips:
            for path, blob in self.repo.files(tip, self.config["issue_root"], self.config["reservations_dir"], counter).items():
                if path == counter or path.startswith(counter + "/"):
                    counters.add(blob)
                for area, number in ID.findall(path.rsplit("/", 1)[1]):
                    next_number[area] = max(next_number.get(area, 1), int(number) + 1)
        for raw in self.repo.read(counters):
            for area, number in ID.findall(raw.decode("utf-8", "replace")):
                next_number[area] = max(next_number.get(area, 1), int(number))
        return next_number

    def dump(self, source):
        """Everything a new service needs to start from Git."""
        heads = self.repo.heads()
        self.repo.fetch(heads.get(BRANCH), heads.get(self.main))
        if source == BRANCH:
            if BRANCH not in heads or self.head(heads[BRANCH]) is None:
                raise Problem("board-state is missing or damaged; use the checkpoint")
            project, entries = self.head(heads[BRANCH]).head["project"], self.log(heads[BRANCH])
            state = State()
            for entry in entries:
                state.add(project, entry)
        else:
            checkpoint = self.last_checkpoint(heads[self.main])
            if not checkpoint:
                raise Problem("main holds no checkpoint")
            problems = self.check(checkpoint, checkpoint["base"])
            if checkpoint["base"] not in self.repo.ancestors(heads[self.main]):
                problems.append("its base is missing from main")
            if problems:
                raise Problem("the checkpoint does not match main", problems)
            project = checkpoint["project"]
            entries = [dict(chain=checkpoint["chain"], entry=dict(
                seq=checkpoint["seq"], at=checkpoint["at"], kind="base", machine=None,
                body=dict({k: checkpoint[k] for k in ("epoch", "baseline", "deferring")}, commit=checkpoint["reconciled"]),
                effect=dict(next=checkpoint["next"], items=checkpoint["items"])))]
        return dict(schema="board-dump.v1", project=project, entries=entries, floors=self.floors(heads))

    def export(self, branch):
        """Write the last known board as ordinary lane folders, on a new local branch."""
        ref = f"refs/heads/{branch}"
        self.repo.git("check-ref-format", ref)
        if self.repo.run("rev-parse", "--verify", "--quiet", ref).returncode == 0:
            raise Problem("that branch already exists")
        head, items, main, origin = self.last_known()
        if not main:
            raise Problem("the main branch has not been fetched")
        config, root = self.config, self.repo.root
        lanes = {status: lane for lane, status in config["lane_statuses"].items()}
        links = board.policy(config)["link_roots"]
        files = self.repo.files(main, config["issue_root"], config["rfc_root"], config["next_id"]["path"], *links)
        cards = self.cards(main)
        moves, changes, missing = {}, {}, []
        for item in items:
            path, _, matter = cards.get(item["id"], (None, None, None))
            if matter is None and item["commit"] and self.repo.has(item["commit"]):
                path, _, matter = self.cards(item["commit"]).get(item["id"], (None, None, None))
            if matter is None:
                missing.append(item["id"])
                continue
            status, fields = item["status"], matter.values
            target = f"{config['issue_root']}/{lanes[status]}/{path.rsplit('/', 1)[1]}"
            updates = dict(status=status, parked_on=None, blocked_by=None)
            if status == "Parked":
                updates["parked_on"] = item["token"] or fields.get("parked_on") or (board.policy(config)["parked_on"] or ["human-review"])[0]
            if status == "Blocked":
                updates["blocked_by"] = item["token"] or fields.get("blocked_by") or "reason-not-recorded"
            if target != path or path not in files or any(fields.get(k) != v for k, v in updates.items()):
                changes[target] = matter.updated(updates)
                if target != path:
                    moves[root / path] = root / target
                    if path in files:
                        changes[path] = None
        left = []
        if moves:
            wanted = [p for p in files if p.endswith(".md")]
            contents = dict(zip(wanted, self.repo.read(files[p] for p in wanted)))
            contents.update({p: d for p, d in changes.items() if d is not None})
            origin_of = {new.relative_to(root).as_posix(): old for old, new in moves.items()}
            rules = board.policy(config)
            for path, data in contents.items():
                if changes.get(path, b"") is None:
                    continue
                updated = issue_board.rewrite_links(data, origin_of.get(path, root / path), root / path, moves, root)
                if updated == data:
                    continue
                if path not in changes and any(fnmatch.fnmatchcase(path, g) for g in rules["protected_globs"]) \
                        and not any(fnmatch.fnmatchcase(path, g) for g in rules["editable_globs"]):
                    left.append(path)
                    continue
                changes[path] = updated
        single = config["next_id"]["mode"] == "single-file"
        for area, number in head["next"].items():
            path = config["next_id"]["path"] + ("" if single else "/" + area)
            raw = self.repo.read([files[path]])[0].decode().strip() if path in files else ""
            current = ID.fullmatch(raw)
            if (current and current[1] == area and int(current[2]) < number) or (not current and not single):
                changes[path] = f"{area}-{number:04}\n".encode()
        with tempfile.TemporaryDirectory() as directory:
            for path, data in [*zip(files, self.repo.read(files.values())), *changes.items()]:
                target = Path(directory).resolve() / path
                if data is None:
                    target.unlink()
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
            errors = board.validate_board(Path(directory).resolve(), config)[1]
            if errors:
                prefix = str(Path(directory).resolve()) + os.sep
                raise Problem("the exported board would not be valid", [str(e).replace(prefix, "") for e in errors])
        commit = main
        if changes:
            commit = self.repo.commit(main, [(f"Export board at operation {head['seq']}", head["at"] // 1000, changes, False)])
        self.repo.git("update-ref", ref, commit, "0" * len(commit))
        return dict(origin, branch=branch, commit=commit, seq=head["seq"], changed=len(changes), missing_text=missing,
                    links_left=left, not_in_state=sorted(cards.keys() - {i["id"] for i in items}))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--config", type=Path, help="board client settings; needed by save and land")
    parser.add_argument("--project", help="project name on the board service")
    commands = parser.add_subparsers(dest="command", required=True)
    save = commands.add_parser("save", help="push operations Git does not hold, then checkpoint main if one is due")
    save.add_argument("--checkpoint", action="store_true", help="make a checkpoint now")
    land = commands.add_parser("land", help="send finished work and its checkpoint to main in one push")
    land.add_argument("--commit", default="HEAD")
    for command in (save, land):
        command.add_argument("--push-main", action="store_true", help="push to main; otherwise only build and check")
    commands.add_parser("status", help="list every card's last known status and age, without the service")
    dump = commands.add_parser("dump", help="collect what a new service needs")
    dump.add_argument("--source", choices=(BRANCH, "checkpoint"), required=True)
    dump.add_argument("--output", type=Path, required=True)
    export = commands.add_parser("export", help="write the board as ordinary folders on a new local branch")
    export.add_argument("--branch", required=True)
    args = parser.parse_args()
    try:
        context = project_config.resolve_context(repo_root=args.repo_root)
        client = None
        if args.command in ("save", "land"):
            if not args.config or not args.project:
                parser.error("--config and --project are required")
            client = board_client.BoardClient.load(args.config, args.project, args.repo_root, "board-git")
        tool = Board(Repo(context.workflow_root, args.remote), context.config, client)
        if args.command == "save":
            result = tool.save()
            if result["commit"]:
                result["checkpoint"] = tool.checkpoint(result["commit"], push=args.push_main, requested=args.checkpoint)
        elif args.command == "land":
            result = tool.land(args.commit, push=args.push_main)
        elif args.command == "status":
            result = tool.status()
        elif args.command == "dump":
            if args.output.exists():
                raise Problem("the output file already exists")
            value = tool.dump(args.source)
            board_client.save(args.output.resolve(), value)
            result = dict(project=value["project"], entries=len(value["entries"]), last=value["entries"][-1]["entry"]["seq"])
        else:
            result = tool.export(args.branch)
    except urllib.error.HTTPError as error:
        error.close()
        result = dict(error=f"the board service answered {error.code}")
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        result = dict(error=str(error), details=getattr(error, "details", []))
    print(json.dumps(result))
    return int("error" in result)


if __name__ == "__main__":
    raise SystemExit(main())
