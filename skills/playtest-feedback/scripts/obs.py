"""Minimal obs-websocket 5.x client. Standard library only."""

import base64
import hashlib
import json
import os
from pathlib import Path
import socket
import struct
import sys
import time
import uuid

METERS = 1 << 16  # InputVolumeMeters, a high-volume event OBS sends only on request


class ObsError(RuntimeError):
    """OBS is unreachable, or refused a request."""

    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


def config_dir():
    """Where this platform's OBS keeps its settings."""
    home = Path.home()
    if sys.platform == "darwin":
        return home / "Library/Application Support/obs-studio"
    if os.name == "nt":
        return Path(os.environ.get("APPDATA", home / "AppData/Roaming")) / "obs-studio"
    flatpak = home / ".var/app/com.obsproject.Studio/config/obs-studio"
    native = Path(os.environ.get("XDG_CONFIG_HOME", home / ".config")) / "obs-studio"
    return flatpak if flatpak.is_dir() and not native.is_dir() else native


def server_settings():
    """Port and password from OBS's own file, so no second copy is stored."""
    found = {"enabled": None, "port": 4455, "password": ""}
    path = config_dir() / "plugin_config/obs-websocket/config.json"
    try:
        saved = json.loads(path.read_text(encoding="utf-8-sig"))
        found.update(
            enabled=saved.get("server_enabled"),
            port=saved.get("server_port", 4455),
            password=saved.get("server_password", ""),
        )
    except (OSError, ValueError):
        pass
    found["port"] = int(os.environ.get("OBS_WEBSOCKET_PORT", found["port"]))
    found["password"] = os.environ.get("OBS_WEBSOCKET_PASSWORD", found["password"])
    return found


class Obs:
    def __init__(self, port=None, password=None, events=0, timeout=10):
        saved = server_settings()
        port = saved["port"] if port is None else port
        password = saved["password"] if password is None else password
        self._buffer = b""
        self._events = []
        try:
            self._sock = socket.create_connection(("127.0.0.1", port), timeout)
            self._upgrade(port)
            self._identify(password, events)
        except (OSError, ValueError, KeyError) as error:
            self.close()
            raise ObsError(f"OBS is not answering on port {port}: {error}") from error
        except ObsError:
            self.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        sock = getattr(self, "_sock", None)
        if sock is not None:
            sock.close()

    def call(self, request, **data):
        """Send one request and return its response data."""
        ident = str(uuid.uuid4())
        try:
            self._send({"op": 6, "d": {"requestType": request, "requestId": ident, "requestData": data}})
            while True:
                message = self._receive()
                if message["op"] == 5:
                    self._events.append(message["d"])
                elif message["op"] == 7 and message["d"]["requestId"] == ident:
                    break
        except (OSError, ValueError) as error:
            raise ObsError(f"Lost OBS during {request}: {error}") from error
        status = message["d"]["requestStatus"]
        if not status["result"]:
            raise ObsError(
                f"{request} failed ({status['code']}): {status.get('comment', 'no detail')}",
                status["code"],
            )
        return message["d"].get("responseData") or {}

    def listen(self, seconds):
        """Yield subscribed events for a period."""
        end = time.monotonic() + seconds
        pending, self._events = self._events, []
        yield from pending
        previous = self._sock.gettimeout()
        try:
            while (left := end - time.monotonic()) > 0:
                self._sock.settimeout(left)
                try:
                    message = self._receive()
                except TimeoutError:
                    return
                except (OSError, ValueError) as error:
                    raise ObsError(f"Lost OBS while listening: {error}") from error
                if message["op"] == 5:
                    yield message["d"]
        finally:
            self._sock.settimeout(previous)

    def _upgrade(self, port):
        key = base64.b64encode(os.urandom(16)).decode()
        self._sock.sendall(
            f"GET / HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\n"
            f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n"
            "Sec-WebSocket-Protocol: obswebsocket.json\r\n\r\n".encode()
        )
        while b"\r\n\r\n" not in self._buffer:
            self._fill()
        head, self._buffer = self._buffer.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise ObsError(f"Port {port} is not an OBS WebSocket server.")

    def _identify(self, password, events):
        hello = self._receive()["d"]
        identity = {"rpcVersion": 1, "eventSubscriptions": events}
        if challenge := hello.get("authentication"):
            def digest(text):
                return base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()
            secret = digest(password + challenge["salt"])
            identity["authentication"] = digest(secret + challenge["challenge"])
        self._send({"op": 1, "d": identity})
        if self._receive()["op"] != 2:
            raise ObsError("OBS did not accept the connection.")

    def _fill(self):
        data = self._sock.recv(65536)
        if not data:
            raise ConnectionError("connection closed")
        self._buffer += data

    def _peek(self, size):
        while len(self._buffer) < size:
            self._fill()
        return self._buffer[:size]

    def _frame(self):
        # Nothing is consumed until the whole frame is here, so a timeout in
        # listen() never leaves the stream part-way through a message.
        first, second = self._peek(2)
        size, start = second & 127, 2
        if size == 126:
            size, start = struct.unpack(">H", self._peek(4)[2:])[0], 4
        elif size == 127:
            size, start = struct.unpack(">Q", self._peek(10)[2:])[0], 10
        body = self._peek(start + size)[start:]
        self._buffer = self._buffer[start + size:]
        return first & 128, first & 15, body

    def _receive(self):
        parts = b""
        while True:
            final, kind, body = self._frame()
            if kind == 8:
                code = struct.unpack(">H", body[:2])[0] if len(body) > 1 else None
                if code == 4009:
                    raise ObsError("OBS rejected the WebSocket password.", code)
                raise ConnectionError(f"OBS closed the connection ({code})")
            if kind == 9:
                self._write(10, body)
            elif kind in (0, 1, 2):
                parts += body
                if final:
                    return json.loads(parts)

    def _send(self, message):
        self._write(1, json.dumps(message).encode())

    def _write(self, kind, body):
        size = len(body)
        if size < 126:
            head = struct.pack(">BB", 128 | kind, 128 | size)
        elif size < 65536:
            head = struct.pack(">BBH", 128 | kind, 254, size)
        else:
            head = struct.pack(">BBQ", 128 | kind, 255, size)
        mask = os.urandom(4)
        self._sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(body)))
