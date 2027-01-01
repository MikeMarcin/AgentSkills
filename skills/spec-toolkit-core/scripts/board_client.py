"""Ask the shadow board service what it would decide, then report what Git did.

Nothing here can change or fail a board command. Every call returns within its share
of a two-second budget, and any problem returns None. The answers grant nothing.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import threading
import time
import urllib.error
from urllib.parse import quote, urlencode, urlsplit
import urllib.request
import uuid

ASK_SECONDS = 1.0
REPORT_SECONDS = 0.6
LIMIT = 1024 * 1024
KEY = re.compile(r"[a-f0-9]{32}")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect would carry the token to another address."""

    def redirect_request(self, *args):
        return None


def alias(value):
    """Stable short name for a path or session, so local names never leave the machine."""
    return hashlib.sha256(str(value).encode()).hexdigest()[:16]


def insist(work):
    """Windows refuses a file for a moment while another process uses or deletes it. Try again."""
    for _ in range(40 if os.name == "nt" else 0):
        try:
            return work()
        except PermissionError:
            time.sleep(0.01)
    return work()


def save(path, value):
    """Replace a private file completely or not at all."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=".board-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(value, stream, sort_keys=True)
            stream.flush()
            os.fsync(stream.fileno())
        insist(lambda: os.replace(name, path))
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise


def read(path):
    return json.loads(insist(lambda: path.read_text(encoding="utf-8")))


def within(seconds, work):
    """Run work in a thread and stop waiting at the deadline.

    Socket timeouts restart with every byte, so they cannot bound a slow reply."""
    box = []

    def run():
        try:
            box.append(work())
        except Exception as error:  # No answer is a normal outcome.
            if isinstance(error, urllib.error.HTTPError):
                error.close()

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(seconds)
    return box[0] if box else None


class BoardClient:
    def __init__(self, url, token, project, state_dir, worktree, session):
        parts = urlsplit(url)
        local = parts.scheme == "http" and parts.hostname in ("127.0.0.1", "localhost", "::1")
        if not (parts.scheme == "https" or local) or not parts.hostname or parts.username or parts.query or parts.fragment:
            raise ValueError("the board service needs an https address")
        self.base = f"{url.rstrip('/')}/v1/projects/{quote(project, safe='')}/"
        self.token = token
        self.state = Path(state_dir) / alias(project)
        self.worktree, self.session = alias(worktree), alias(session)
        # No proxy: the address is on a private network and the header is a credential.
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)

    @classmethod
    def load(cls, config, project, worktree, session):
        config = Path(config)
        value = json.loads(config.read_text(encoding="utf-8"))
        return cls(value["url"], (config.parent / value["token_file"]).read_text(encoding="utf-8").strip(),
                   project, config.parent / value.get("state_dir", "state"), worktree, session)

    def send(self, route, body=None, timeout=10):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.base + route, data=data, headers={
            "Authorization": "Bearer " + self.token, "Content-Type": "application/json"})
        with self.opener.open(request, timeout=timeout) as response:
            raw = response.read(LIMIT + 1)
        reply = json.loads(raw)
        if len(raw) > LIMIT or not isinstance(reply, dict) or reply.get("schema") != "board.v1":
            raise ValueError("unexpected reply")
        return reply

    def exchange(self, route, body, seconds):
        def work():
            reply = self.send(route, body, seconds)
            if reply.get("key") != body["key"]:
                raise ValueError("reply for another operation")
            return reply
        return within(seconds, work)

    def pending(self, key):
        return self.state / "pending" / (key + ".json")

    def ask(self, action, base, **fields):
        """Return a handle for report(). Its `answer` is None when there was no answer."""
        try:
            key = uuid.uuid4().hex
            body = dict(key=key, action=action, base=base, worktree=self.worktree, session=self.session, **fields)
            # Work done under a claim names the epoch of that claim. Taking the claim again does not.
            if fields.get("from") == "In Progress" != fields.get("to") and self.claim_file(fields["id"]).exists():
                body["epoch"] = read(self.claim_file(fields["id"]))["epoch"]
            save(self.pending(key), dict(ask=body))
            reply = self.exchange("ask", body, ASK_SECONDS)
            handle = dict(ask=body, answer=reply and reply.get("answer"))
            if reply:
                # An answer is an acknowledgement. Keep it, so a lost service can be rebuilt.
                handle.update(epoch=reply["epoch"], entries=reply["entries"])
                save(self.pending(key), handle)
            return handle
        except Exception:
            return None

    def report(self, handle, outcome, **fields):
        """Save what Git did, then try to deliver it. Undelivered reports wait for flush()."""
        try:
            entry = dict({k: handle[k] for k in ("ask", "epoch", "entries") if k in handle},
                         report=dict(key=handle["ask"]["key"], outcome=outcome, answered=bool(handle["answer"]), **fields))
            save(self.pending(handle["ask"]["key"]), entry)
            # After one timeout, do not make the command wait for a second.
            return self.deliver(entry, REPORT_SECONDS) if handle["answer"] else None
        except Exception:
            return None

    def deliver(self, entry, seconds):
        key = entry["ask"]["key"]

        def work():
            try:
                reply = self.send("report", dict(entry["report"], ask=entry["ask"]), seconds)
            except urllib.error.HTTPError as error:
                error.close()
                # The service understood and will never accept it. Retrying would block the queue.
                return dict(refused=error.code) if error.code in (400, 409) else None
            return reply if reply.get("key") == key else None

        reply = within(seconds, work)
        if reply and "refused" in reply:
            save(self.state / "refused" / (key + ".json"), dict(entry, status=reply["refused"]))
            insist(lambda: self.pending(key).unlink(missing_ok=True))
        elif reply:
            # The receipt stays until Git holds the operation, so a lost service can be rebuilt.
            save(self.state / "receipts" / (key + ".json"), dict(entry, receipt=reply))
            self.remember_claim(entry, reply)
            insist(lambda: self.pending(key).unlink(missing_ok=True))
        return reply

    def claim_file(self, card):
        return self.state / "claims" / (card + ".json")

    def remember_claim(self, entry, reply):
        """Keep the epoch a claim was made in. A rebuilt service refuses older claims."""
        ask = entry["ask"]
        if entry["report"]["outcome"] not in ("committed", "written") or "id" not in ask:
            return
        if ask["action"] == "claim" or ask.get("to") == "In Progress":
            epoch = entry.get("epoch", reply["epoch"]) if reply["replayed"] else reply["epoch"]
            save(self.claim_file(ask["id"]), dict(epoch=epoch))
        else:
            insist(lambda: self.claim_file(ask["id"]).unlink(missing_ok=True))

    def seed(self, baseline):
        reply = self.send("seed", baseline)
        save(self.state / "receipts" / "seed.json", dict(receipt=reply))
        return reply

    def kept(self):
        """Every log entry this machine still holds, by the file that holds it."""
        found = {}
        for path in sorted([*(self.state / "receipts").glob("*.json"), *(self.state / "pending").glob("*.json")]):
            try:
                value = read(path)
                found[path] = value.get("entries", []) + value.get("receipt", {}).get("entries", [])
            except (OSError, ValueError):
                continue  # Delivered and moved by another process.
        return found

    def recover(self):
        """Give a service that is being rebuilt everything this machine was told."""
        entries = {(e["entry"]["seq"], e["chain"]): e for held in self.kept().values() for e in held}
        entries = [entries[k] for k in sorted(entries)]
        result = dict(sent=len(entries), contradicted=0)
        for start in range(0, len(entries), 200):
            result["contradicted"] += self.send("recover", dict(entries=entries[start:start + 200]))["contradicted"]
        return result

    def flush(self, seconds=10):
        """Deliver saved reports, oldest first. Return how many are still waiting."""
        waiting = []
        for path in (self.state / "pending").glob("*.json"):
            try:
                entry = read(path)
                if KEY.fullmatch(path.stem) and "report" in entry:
                    waiting.append((path.stat().st_mtime, path.stem, entry))
            except (OSError, ValueError):
                continue  # Another process delivered it, or it is not ours to judge.
        deadline = time.monotonic() + seconds
        left = len(waiting)
        for _, _, entry in sorted(waiting, key=lambda w: w[:2]):
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not self.deliver(entry, min(remaining, 5)):
                break
            left -= 1
        return left


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--project", required=True)
    parser.add_argument("--worktree", default=os.getcwd())
    parser.add_argument("--session", default="cli")
    commands = parser.add_subparsers(dest="command", required=True)
    seed = commands.add_parser("seed", help="upload a project's baseline once")
    seed.add_argument("baseline", type=Path)
    items = commands.add_parser("items", help="show the service's view of named cards")
    items.add_argument("id", nargs="+")
    commands.add_parser("totals", help="count results by kind")
    commands.add_parser("flush", help="deliver saved reports")
    commands.add_parser("recover", help="send kept receipts to a service that is being rebuilt")
    args = parser.parse_args()
    client = BoardClient.load(args.config, args.project, args.worktree, args.session)
    if args.command == "flush":
        left = client.flush()
        print(json.dumps(dict(waiting=left)))
        return int(bool(left))
    try:
        if args.command == "seed":
            result = client.seed(json.loads(args.baseline.read_text(encoding="utf-8")))
            result.pop("entries")
        elif args.command == "recover":
            result = client.recover()
        elif args.command == "items":
            result = client.send("items?" + urlencode([("id", i) for i in args.id]))
        else:
            result = client.send("totals")
    except (OSError, ValueError) as error:
        print(json.dumps(dict(error=str(error))))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
