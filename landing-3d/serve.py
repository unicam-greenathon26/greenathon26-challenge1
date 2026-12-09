#!/usr/bin/env python3
"""Serve the landing page and forward its questions to the Heritage RAG API.

    python3 serve.py                 # this computer only: http://127.0.0.1:7426
    HOST=0.0.0.0 python3 serve.py    # everyone on the same network: it prints the address to hand out
    RAG_URL=http://127.0.0.1:9000 PORT=8700 python3 serve.py

The RAG lives in ../heritage_rag and is started separately (../run.sh serve). This file never
imports or edits it: it only relays /api/* and /media/* over HTTP, so the page keeps working
(with its saved examples) when the RAG is stopped, rebuilt or changed.
"""
import json
import os
import socket
import socketserver
import subprocess
import threading
import time
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

RAG = os.environ.get("RAG_URL", "http://127.0.0.1:8000").rstrip("/")
PORT = int(os.environ.get("PORT", "7426"))
HERE = os.path.dirname(os.path.abspath(__file__))
HOST = os.environ.get("HOST", "127.0.0.1")
RELAYED = ("/api/", "/media/")
# Visitors can only reach what the page itself uses; the rest of the RAG API stays private to this computer.
ALLOWED_GET = ("/api/stats", "/api/search", "/media/")
ALLOWED_POST = ("/api/ask", "/api/verify")
MAX_BODY = 64 * 1024
ASK_SLOTS = threading.BoundedSemaphore(3)      # at most three questions being answered at once


def _local_name() -> str:
    """This Mac's network name (e.g. MacBook-Pro-6), or "" when it cannot be read."""
    try:
        return subprocess.run(["scutil", "--get", "LocalHostName"], capture_output=True, text=True, timeout=3).stdout.strip()
    except Exception:
        return ""


def _lan_ip() -> str:
    """The address other devices on the network use to reach this computer, or ""."""
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.connect(("10.255.255.255", 1))
        ip = probe.getsockname()[0]
        probe.close()
        return ip
    except OSError:
        return ""


NAME = _local_name()
LAN_IP = _lan_ip() if HOST not in ("127.0.0.1", "localhost") else ""
# The page answers only to the addresses listed here. When shared on the network that is this computer's
# IP address and its .local name. Many managed networks (universities, offices) do not pass .local names
# between devices, so the IP address is the link that reliably works. NAME_ONLY=1 refuses the IP address;
# ALLOWED_HOSTS="a.example,b.example" adds more names (for example a tunnel's address).
ALLOWED_HOSTS = {"localhost", "127.0.0.1", "[::1]"} | ({f"{NAME}.local".lower()} if NAME else set()) \
    | ({LAN_IP} if LAN_IP and os.environ.get("NAME_ONLY") != "1" else set()) \
    | {h.strip().lower() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()}


_ip_cache = {"at": 0.0, "ip": ""}


def _current_ip() -> str:
    """This computer's address right now. It changes when the computer joins another network
    (for example a phone hotspot), so it is looked up again every 20 seconds."""
    if HOST in ("127.0.0.1", "localhost") or os.environ.get("NAME_ONLY") == "1":
        return ""
    now = time.monotonic()
    if now - _ip_cache["at"] > 20:
        _ip_cache["at"], _ip_cache["ip"] = now, _lan_ip()
    return _ip_cache["ip"]


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=HERE, **kwargs)

    def log_message(self, fmt, *args):
        if getattr(self, "path", "").startswith(RELAYED):     # malformed requests have no path
            super().log_message(fmt, *args)

    def _send(self, status, ctype, data):
        self.send_response(status)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _relay(self):
        body = None
        if self.command == "POST":
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                return self._send(413, "application/json", b'{"error":"question too long"}')
            body = self.rfile.read(length)
        req = urllib.request.Request(RAG + self.path, data=body, method=self.command,
                                     headers={"Content-Type": self.headers.get("Content-Type") or "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=240) as res:
                return self._send(res.status, res.headers.get("Content-Type"), res.read())
        except urllib.error.HTTPError as err:
            return self._send(err.code, err.headers.get("Content-Type"), err.read())
        except Exception as err:  # RAG stopped, restarting or too slow
            return self._send(502, "application/json", json.dumps({"error": "rag_unreachable", "detail": str(err)[:200]}).encode())

    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").strip().lower()
        if host.startswith("["):                # [::1]:8642
            host = host.split("]")[0] + "]"
        else:
            host = host.rsplit(":", 1)[0] if ":" in host else host
        if host.rstrip(".") in ALLOWED_HOSTS or host == _current_ip():
            return True
        self._send(404, "text/plain; charset=utf-8", b"Not found.\n")
        return False

    def do_HEAD(self):
        if self._host_ok():
            super().do_HEAD()

    def list_directory(self, path):            # no folder listings
        self.send_error(404)
        return None

    def do_GET(self):
        if not self._host_ok():
            return
        path = self.path.split("?")[0]
        if path == "/rag.json":
            # the RAG's own interface listens on this computer only, so only local visitors get its address
            local = self.client_address[0] in ("127.0.0.1", "::1")
            return self._send(200, "application/json", json.dumps({"base": RAG if local else None}).encode())
        if path.startswith(RELAYED):
            if not path.startswith(ALLOWED_GET):
                return self._send(404, "application/json", b'{"error":"not found"}')
            return self._relay()
        return super().do_GET()

    def do_POST(self):
        if not self._host_ok():
            return
        if self.path.split("?")[0] not in ALLOWED_POST:
            return self._send(404, "application/json", b'{"error":"not found"}')
        if not ASK_SLOTS.acquire(blocking=False):
            return self._send(429, "application/json", b'{"error":"busy"}')
        try:
            return self._relay()
        finally:
            ASK_SLOTS.release()


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def server_bind(self):
        # The stock version looks up this computer's DNS name here, which stalls start-up for many
        # seconds on networks with a slow resolver. The name is not needed.
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


if __name__ == "__main__":
    if HOST in ("127.0.0.1", "localhost"):
        links = [f"http://127.0.0.1:{PORT}"]
    else:
        links = [f"http://{h}:{PORT}" for h in sorted(ALLOWED_HOSTS - {"localhost", "127.0.0.1", "[::1]"}, key=lambda h: not h[0].isdigit())]
    server = Server((HOST, PORT), Handler)      # bound and listening before the link is printed
    print(f"Landing page -> {links[0] if links else 'no shareable address found'}   (questions relayed to {RAG})", flush=True)
    for extra in links[1:]:
        print(f"            or -> {extra}", flush=True)
    server.serve_forever()
