"""Serve the page. Listens on loopback only; Tailscale Serve provides HTTPS and keeps strangers out."""
import argparse
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
import threading
import time
import urllib.error
import urllib.request

from .summary import Record, summary

FRESH_SECONDS = 10
PAGE = Path(__file__).with_name("page.html").read_bytes()


def policy(page):
    """Only the page's own script and style may run, so nothing the service returns can."""
    def hashes(tag):
        return " ".join("'sha256-" + base64.b64encode(hashlib.sha256(m).digest()).decode() + "'"
                        for m in re.findall(rb"<" + tag + rb">(.*?)</" + tag + rb">", page, re.S))
    return ("default-src 'none'; connect-src 'self'; img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; "
            f"script-src {hashes(b'script')}; style-src {hashes(b'style')}")


class Reader:
    """Follows the service's log. It only ever sends GET."""

    def __init__(self, settings, token, clock=time.time):
        self.settings, self.token, self.clock = settings, token, clock
        self.lock, self.records, self.asked, self.value = threading.Lock(), {}, 0, None

    def get(self, project, action):
        request = urllib.request.Request(f"{self.settings['service']}/v1/projects/{project}/{action}",
                                         headers={"Authorization": "Bearer " + self.token})
        with urllib.request.urlopen(request, timeout=8) as response:
            return json.load(response)

    def follow(self, project):
        record = self.records.get(project) or Record(project)
        while True:
            page = self.get(project, f"log?after={record.seq}")
            if record.seq and (page["epoch"] != record.epoch or page["chain_after"] != record.chain):
                record = Record(project)  # The service was rebuilt or went back to a backup.
                continue
            record.epoch = page["epoch"]
            for found in page["entries"]:
                record.add(found["entry"], found["chain"])
            if not page["entries"]:
                self.records[project] = record
                return record

    def read(self):
        """The current summary, or the last good one with the reason it is old."""
        with self.lock:
            now = self.clock()
            if self.value is None or now - self.asked >= FRESH_SECONDS:
                self.asked = now
                try:
                    records = [self.follow(p) for p in self.settings["projects"]]
                    extra = {p: self.get(p, "totals")["unsaved"] for p in self.settings["projects"]}
                    self.value = dict(summary(self.settings, records, extra, int(now * 1000)), problem=None)
                except (OSError, ValueError, KeyError) as error:
                    code = getattr(error, "code", None)
                    if code:
                        error.close()
                    print("dashboard: " + type(error).__name__ + (f" {code}" if code else ""), file=sys.stderr, flush=True)
                    problem = ("The service is being restored and is not answering questions yet." if code == 503 else
                               "The service refused this page's token." if code in (401, 404) else "The service is not answering.")
                    self.value = dict(self.value or {}, problem=problem)
            return self.value


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        pass

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("", "/"):
            return self.reply(200, "text/html; charset=utf-8", PAGE)
        if path == "/data.json":
            return self.reply(200, "application/json", json.dumps(self.server.reader.read()).encode())
        if path == "/healthz":
            return self.reply(200, "application/json", b'{"ok":true}')
        self.reply(404, "text/plain", b"not found")

    def reply(self, status, kind, data):
        self.send_response(status)
        for name, value in (("Content-Type", kind), ("Content-Length", str(len(data))), ("Cache-Control", "no-store"),
                            ("Content-Security-Policy", self.server.policy), ("X-Content-Type-Options", "nosniff"),
                            ("Referrer-Policy", "no-referrer")):
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)


def server(settings, token, port):
    made = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    made.daemon_threads, made.reader, made.policy = True, Reader(settings, token), policy(PAGE)
    return made


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="holds settings.json and token")
    parser.add_argument("--port", type=int, default=8081)
    args = parser.parse_args()
    settings = json.loads((args.folder / "settings.json").read_text(encoding="utf-8"))
    server(settings, (args.folder / "token").read_text().strip(), args.port).serve_forever()


if __name__ == "__main__":
    main()
