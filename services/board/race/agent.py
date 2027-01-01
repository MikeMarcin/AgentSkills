"""One machine's side of the race tests. Reads one JSON command per line and answers with one.

The coordinator, race.py, starts it over SSH. It uses the shipped client and the real board
commands, and keeps everything in its own folder, never in ~/.implement-rfc.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import platform
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import time
import urllib.error
from urllib.parse import urlsplit

COMMIT = "a" * 40


class Agent:
    def __init__(self, folder, scripts):
        self.folder, self.scripts = folder, scripts
        self.home, self.repo = folder / "home", folder / "repo"
        self.settings = self.home / "board/settings.json"
        self.asks = {}

    def client(self, session, project=None):
        import board_client
        return board_client.BoardClient.load(self.settings, project or self.project, self.repo, session)

    @property
    def project(self):
        return next(iter(json.loads(self.settings.read_text(encoding="utf-8"))["projects"]))

    def hello(self):
        return dict(system=platform.system(), machine=platform.machine(), python=platform.python_version(), now=time.time())

    def configure(self, url, project, options):
        self.settings.parent.mkdir(parents=True, exist_ok=True)
        self.settings.write_text(json.dumps(dict(url=url, token_file="board.token", projects={project: options})), encoding="utf-8")
        return {}

    def clone(self, remote, name):
        self.git("clone", "-q", remote, str(self.repo), cwd=self.folder)
        for key, value in (("user.name", name), ("user.email", name + "@example.invalid"), ("maintenance.auto", "false"),
                           # Git for Windows hangs when it pushes to a git:// address with this on.
                           ("sendpack.sideband", "false")):
            self.git("config", key, value)
        return {}

    def has_repo(self):
        return dict(present=self.repo.exists())

    def spare_token(self, name):
        """A second token on this machine, for the access checks."""
        path = self.settings.with_name(name + ".token")
        if not path.exists():
            path.write_text(secrets.token_urlsafe(32) + "\n", encoding="utf-8")
            path.chmod(0o600)
        return dict(token_sha256=hashlib.sha256(path.read_text().strip().encode()).hexdigest())

    def fork(self):
        """Work on a copy of this machine's settings and receipts until unfork()."""
        shutil.copytree(self.folder / "home", self.folder / "home-rebuild")
        self.home = self.folder / "home-rebuild"
        self.settings = self.home / "board/settings.json"
        return {}

    def unfork(self):
        self.home = self.folder / "home"
        self.settings = self.home / "board/settings.json"
        shutil.rmtree(self.folder / "home-rebuild")
        return {}

    def git(self, *args, cwd=None):
        result = subprocess.run(["git", *args], cwd=cwd or self.repo, capture_output=True, text=True, timeout=120)
        if result.returncode:
            raise RuntimeError(result.stderr[-500:])
        return dict(output=result.stdout.strip())

    # Straight through the client.

    def ask(self, at, asks):
        """Ask all at one moment, each in its own thread, and say when each left and returned."""
        def one(spec):
            client = self.client(spec["session"])
            time.sleep(max(0, at + spec.get("wait", 0) - time.time()))
            sent = time.time()
            if spec.get("lost"):
                handle = self.lose(client, spec)
            else:
                handle = client.ask(spec["action"], COMMIT, **spec["fields"])
            self.asks[handle["ask"]["key"]] = (spec["session"], handle)
            return dict(key=handle["ask"]["key"], answer=handle["answer"], sent=sent, done=time.time())
        with ThreadPoolExecutor(len(asks)) as pool:
            return dict(asks=list(pool.map(one, asks)))

    def lose(self, client, spec):
        """Send a whole request and hang up without reading the answer."""
        import uuid
        import board_client
        body = dict(key=uuid.uuid4().hex, action=spec["action"], base=COMMIT, worktree=client.worktree,
                    session=client.session, **spec["fields"])
        handle = dict(ask=body, answer=None)
        board_client.save(client.pending(body["key"]), dict(ask=body))
        data, url = json.dumps(body).encode(), urlsplit(client.base)
        with socket.create_connection((url.hostname, url.port or (443 if url.scheme == "https" else 80)), timeout=5) as raw:
            if url.scheme == "https":
                raw = ssl.create_default_context().wrap_socket(raw, server_hostname=url.hostname)
            raw.sendall(f"POST {url.path}ask HTTP/1.1\r\nHost: {url.netloc}\r\nAuthorization: Bearer {client.token}\r\n"
                        f"Content-Length: {len(data)}\r\n\r\n".encode() + data)
            raw.close()
        return handle

    def again(self, keys, seconds=60):
        """Repeat questions until each is answered, as a client does after a lost reply."""
        import board_client
        deadline, found = time.time() + seconds, []
        for key in keys:
            session, handle = self.asks[key]
            client = self.client(session)
            while True:
                try:
                    reply = client.send("ask", handle["ask"], 3)
                    break
                except (OSError, ValueError):
                    if time.time() > deadline:
                        raise
                    time.sleep(0.1)
            handle.update(answer=reply["answer"], epoch=reply["epoch"], entries=reply["entries"])
            board_client.save(client.pending(key), handle)
            found.append(dict(key=key, answer=reply["answer"], replayed=reply["replayed"]))
        return dict(asks=found)

    def report(self, reports):
        results = []
        for item in reports:
            session, handle = self.asks[item["key"]]
            fields = {k: v for k, v in item.items() if k in ("commit", "ids", "reason")}
            reply = None
            for _ in range(100):
                reply = self.client(session).report(handle, item["outcome"], **fields)
                if reply:
                    break
                time.sleep(0.2)
            results.append(reply and {k: reply.get(k) for k in ("seq", "result", "detail", "current", "refused")})
        return dict(reports=results)

    def get(self, route, project=None, token_file=None, token=None):
        client = self.client("probe", project)
        if token_file:
            token = (self.settings.parent / token_file).read_text(encoding="utf-8").strip()
        client.token = token or client.token
        try:
            return dict(status=200, body=client.send(route))
        except urllib.error.HTTPError as error:
            error.close()
            return dict(status=error.code)

    def recover(self):
        return self.client("probe").recover()

    # The real commands.

    def env(self, session):
        return dict(os.environ, IMPLEMENT_RFC_HOME=str(self.home), CLAUDE_CODE_SESSION_ID=session, PYTHONUTF8="1")

    def script(self, name, args, at=0, session="race"):
        time.sleep(max(0, at - time.time()))
        sent = time.time()
        result = subprocess.run([sys.executable, "-B", str(self.scripts / name), *args], cwd=self.repo if self.repo.exists() else self.folder,
                                capture_output=True, text=True, env=self.env(session), timeout=300)
        return dict(code=result.returncode, output=result.stdout, error=result.stderr[-2000:], sent=sent, done=time.time())

    def git_command(self, args):
        return self.git(*args)

    def vacant(self, name):
        (self.folder / name).unlink(missing_ok=True)
        return dict(path=str(self.folder / name))

    def synced(self):
        """Do the background work now. If a background process already is, wait for its result."""
        state = self.client("probe").state
        result = json.loads(self.script("board_shadow.py", ["sync"])["output"])
        deadline = time.time() + 90
        while result.get("result") == "another process is syncing" and time.time() < deadline:
            time.sleep(0.2)
            if not (state / "sync.lock").exists() and not (state / "sync.want").exists():
                result = json.loads((state / "sync.json").read_text(encoding="utf-8"))
        return result

    def write(self, name, text):
        (self.folder / name).write_text(text, encoding="utf-8")
        return dict(path=str(self.folder / name))

    def kept(self, after=0):
        """Every operation this machine was told about, by its random key."""
        keys = set()
        for held in self.client("probe").kept().values():
            for item in held:
                if item["entry"]["seq"] <= after:
                    continue
                body = item["entry"]["body"]
                keys |= {part["key"] for part in (body.get("ask"), body.get("report")) if part}
        return dict(keys=sorted(keys))

    # A service on this machine's loopback, for rehearsals and for rebuilding without the NAS.

    def admin(self, args, data=None):
        folder = self.folder / "service"
        folder.mkdir(mode=0o700, exist_ok=True)
        result = subprocess.run([sys.executable, "-B", "-m", "board_service", "--data", str(folder), *args], input=data,
                                cwd=self.scripts.parents[2] / "services/board", capture_output=True, text=True, timeout=120)
        return dict(code=result.returncode, output=result.stdout, error=result.stderr[-1000:])

    def serve(self, port):
        self.server = subprocess.Popen([sys.executable, "-B", "-m", "board_service", "--data", str(self.folder / "service"),
                                        "serve", "--port", str(port)], cwd=self.scripts.parents[2] / "services/board",
                                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True)
        if not self.server.stdout.readline().startswith("ready"):
            raise RuntimeError("the service did not start")
        return {}

    def halt(self):
        self.server.kill()
        self.server.wait(timeout=10)
        self.server.stdout.close()
        return {}

    def discard(self):
        """Delete the database, as if the machine that held it were gone."""
        shutil.rmtree(self.folder / "service", onerror=writable)
        return {}


def writable(function, path, _):
    """Git marks its object files read-only, and Windows refuses to delete those."""
    os.chmod(path, 0o700)
    function(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, required=True)
    args = parser.parse_args()
    scripts = Path(__file__).resolve().parents[3] / "skills/spec-toolkit-core/scripts"
    sys.path.insert(0, str(scripts))
    args.folder.mkdir(parents=True, exist_ok=True)
    agent = Agent(args.folder.resolve(), scripts)
    # The board commands must never read this pipe.
    lines, answers = os.fdopen(os.dup(0), encoding="utf-8"), os.fdopen(os.dup(1), "w", encoding="utf-8")
    null = os.open(os.devnull, os.O_RDWR)
    os.dup2(null, 0)
    os.dup2(2, 1)
    for line in lines:
        command = json.loads(line)
        try:
            value = getattr(agent, command.pop("do"))(**command)
        except Exception as error:  # The coordinator decides what a failure means.
            value = dict(failed=f"{type(error).__name__}: {error}"[:1500])
        answers.write(json.dumps(value) + "\n")
        answers.flush()


if __name__ == "__main__":
    main()
