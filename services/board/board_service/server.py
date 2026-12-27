"""HTTP front for the store. Listens on loopback only; Tailscale Serve provides HTTPS."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import re
import sqlite3
import sys
from urllib.parse import parse_qs, urlsplit

from . import rules
from .store import Conflict, Denied, Recovering, encode

BEARER = re.compile(r"Bearer ([A-Za-z0-9_-]{43})")
ROUTE = re.compile(r"/v1/projects/([A-Za-z0-9][A-Za-z0-9._-]{0,63})/(seed|ask|report|items|totals|log|saved|recover|reconcile|settle|open|operations/[a-f0-9]{32})")
LIMIT = 64 * 1024
SEED_LIMIT = 4 * 1024 * 1024
LOOPBACK = ("127.0.0.1", "::1")


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, store):
        if address[0] not in LOOPBACK:
            raise ValueError("the board service listens on loopback only")
        self.store = store
        super().__init__(address, Handler)

    def handle_error(self, request, client_address):
        print("board: connection error", file=sys.stderr, flush=True)


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        pass  # The default log line includes the request path.

    def reply(self, status, body):
        data = encode(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def body(self, limit):
        length = self.headers.get("Content-Length", "")
        if self.headers.get("Transfer-Encoding") or not re.fullmatch(r"[0-9]{1,9}", length):
            raise rules.Invalid("content length required")
        if int(length) > limit:
            raise rules.Invalid("request too large")
        data = self.rfile.read(int(length))
        if len(data) != int(length):
            raise rules.Invalid("incomplete request")
        try:
            return json.loads(data)
        except (ValueError, RecursionError):
            raise rules.Invalid("invalid JSON") from None

    def handle_request(self, method):
        try:
            url = urlsplit(self.path)
            if method == "GET" and url.path == "/healthz":
                return self.reply(200, dict(ok=True))
            token = BEARER.fullmatch(self.headers.get("Authorization", ""))
            store = self.server.store
            machine = token and store.authenticate(token[1])
            if not machine:
                return self.reply(401, dict(error="authentication required"))
            route = ROUTE.fullmatch(url.path)
            if not route:
                raise Denied("not found")
            project, action = route.groups()
            if method == "POST" and action in ("seed", "ask", "report", "saved", "recover", "reconcile", "settle"):
                body = self.body(SEED_LIMIT if action in ("seed", "recover", "reconcile") else LIMIT)
                return self.reply(200, getattr(store, action)(machine, project, body))
            if method == "GET" and action == "items":
                return self.reply(200, store.items(machine, project, parse_qs(url.query).get("id", [])))
            if method == "GET" and action == "log":
                after = re.fullmatch(r"after=([0-9]{1,15})", url.query)
                if not after:
                    raise rules.Invalid("invalid after")
                return self.reply(200, store.log(machine, project, int(after[1])))
            if method == "GET" and action in ("totals", "open"):
                return self.reply(200, getattr(store, action)(machine, project))
            if method == "GET" and action.startswith("operations/"):
                return self.reply(200, store.operation(machine, project, action.split("/")[1]))
            raise Denied("not found")
        except rules.Invalid as error:
            self.close_connection = True
            self.reply(400, dict(error=str(error)))
        except Conflict as error:
            self.reply(409, dict(error=str(error)))
        except Denied:
            self.reply(404, dict(error="not found"))
        except Recovering as error:
            self.reply(503, dict(error=str(error)))
        except sqlite3.Error:
            print("board: storage unavailable", file=sys.stderr, flush=True)
            self.reply(503, dict(error="storage unavailable"))

    def do_GET(self):
        self.handle_request("GET")

    def do_POST(self):
        self.handle_request("POST")
