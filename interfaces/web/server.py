"""V5 Web Dashboard server (standard library only).

Security model
- Binds to 127.0.0.1 by default.
- Every /api request needs the per-launch token in the X-Harness-Token header. The token is
  handed to the browser in the URL *fragment* (never sent to the server or written to logs).
- On loopback binds the Host header must be a loopback name (blocks DNS rebinding).
- POST requests must be application/json and no larger than web.max_body_bytes.
- Output directories are chosen by the server; clients cannot pick file paths.
- Static files come from a fixed whitelist; CSP forbids inline script and external resources.
This is a local admin tool, not a hardened public web service.
"""
from __future__ import annotations

import hmac
import json
import re
import secrets
import sys
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from core.errors import HarnessError

STATIC_DIR = Path(__file__).resolve().parent / "static"
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}
LOOPBACK = {"127.0.0.1", "localhost", "::1", "[::1]"}
ROUTES: list[tuple[str, re.Pattern[str], str]] = [
    ("GET", re.compile(r"^/api/status$"), "status"),
    ("POST", re.compile(r"^/api/rediscover$"), "rediscover"),
    ("GET", re.compile(r"^/api/factories$"), "factories"),
    ("GET", re.compile(r"^/api/factories/([\w.-]+)$"), "factory"),
    ("POST", re.compile(r"^/api/factories/([\w.-]+)/health$"), "health"),
    ("GET", re.compile(r"^/api/factories/([\w.-]+)/examples$"), "examples"),
    ("GET", re.compile(r"^/api/factories/([\w.-]+)/templates$"), "templates"),
    ("POST", re.compile(r"^/api/validate$"), "validate"),
    ("POST", re.compile(r"^/api/generate$"), "generate"),
    ("GET", re.compile(r"^/api/jobs$"), "jobs"),
    ("GET", re.compile(r"^/api/jobs/([\w.-]+)$"), "job"),
    ("GET", re.compile(r"^/api/jobs/([\w.-]+)/download$"), "download"),
]


class DashboardServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, app, token: str):
        super().__init__(address, Handler)
        self.app = app
        self.service = app.service
        self.token = token
        self.max_body = int(app.config.data["web"].get("max_body_bytes", 2_000_000))
        self.loopback_only = address[0] in LOOPBACK

    @property
    def allowed_hosts(self) -> set[str]:
        port = self.server_address[1]
        return {f"{h}:{port}" for h in LOOPBACK} | {"localhost", "127.0.0.1"}


class Handler(BaseHTTPRequestHandler):
    server: DashboardServer
    server_version = "HarnessDashboard/5"
    protocol_version = "HTTP/1.1"

    # ------------------------------------------------------------- plumbing
    def log_message(self, fmt: str, *args: Any) -> None:  # quiet, no query strings/tokens
        sys.stderr.write("[dashboard] %s %s\n" % (self.command, urlparse(self.path).path))

    def _send(self, status: int, body: bytes, ctype: str, extra: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")  # unread request bodies must not leak into the next request
        self.close_connection = True
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
                         "img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status: int, data: Any) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _error(self, status: int, message: str) -> None:
        self._json(status, {"error": message})

    def _host_ok(self) -> bool:
        if not self.server.loopback_only:
            return True
        return (self.headers.get("Host") or "").lower() in self.server.allowed_hosts

    def _auth_ok(self) -> bool:
        supplied = self.headers.get("X-Harness-Token", "")
        return hmac.compare_digest(supplied.encode(), self.server.token.encode())

    def _read_json(self) -> dict[str, Any]:
        if "application/json" not in (self.headers.get("Content-Type") or ""):
            raise HarnessError("Content-Type must be application/json.")
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            raise HarnessError("Invalid Content-Length.")
        if length <= 0:
            raise HarnessError("Empty request body.")
        if length > self.server.max_body:
            raise _TooLarge()
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise HarnessError(f"Request body is not valid JSON: {exc}")
        if not isinstance(data, dict):
            raise HarnessError("Request body must be a JSON object.")
        return data

    # ------------------------------------------------------------- dispatch
    def do_HEAD(self) -> None:
        self._handle("GET")

    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def do_PUT(self) -> None:
        self._error(HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed.")

    do_DELETE = do_PATCH = do_PUT

    def _handle(self, method: str) -> None:
        path = urlparse(self.path).path
        if not self._host_ok():
            return self._error(HTTPStatus.FORBIDDEN, "Host not allowed.")
        if method == "GET" and path in STATIC_FILES:
            name, ctype = STATIC_FILES[path]
            try:
                return self._send(200, (STATIC_DIR / name).read_bytes(), ctype)
            except OSError:
                return self._error(HTTPStatus.NOT_FOUND, "Static file missing.")
        if not path.startswith("/api/"):
            return self._error(HTTPStatus.NOT_FOUND, "Not found.")
        if not self._auth_ok():
            return self._error(HTTPStatus.UNAUTHORIZED, "Missing or invalid token. Open the dashboard using the URL printed by the Harness.")
        for verb, pattern, name in ROUTES:
            match = pattern.match(path)
            if match:
                if verb != method:
                    return self._error(HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed.")
                try:
                    return getattr(self, f"_r_{name}")(*match.groups())
                except _TooLarge:
                    return self._error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "Request body too large.")
                except HarnessError as exc:
                    return self._error(HTTPStatus.BAD_REQUEST, str(exc))
                except Exception as exc:  # never leak internals to the browser
                    sys.stderr.write(f"[dashboard] internal error: {exc!r}\n")
                    return self._error(HTTPStatus.INTERNAL_SERVER_ERROR, "Internal error.")
        return self._error(HTTPStatus.NOT_FOUND, "Unknown API route.")

    # --------------------------------------------------------------- routes
    @property
    def svc(self):
        return self.server.service

    def _r_status(self) -> None:
        self._json(200, self.svc.status())

    def _r_rediscover(self) -> None:
        self._json(200, self.svc.rediscover())

    def _r_factories(self) -> None:
        self._json(200, {"factories": self.svc.list_factories()})

    def _r_factory(self, fid: str) -> None:
        self._json(200, self.svc.factory_details(fid))

    def _r_health(self, fid: str) -> None:
        self.svc._factory(fid)
        self._json(200, self.svc.factory_health(fid))

    def _r_examples(self, fid: str) -> None:
        self._json(200, {"examples": self.svc.examples(fid)})

    def _r_templates(self, fid: str) -> None:
        self._json(200, self.svc.templates(fid))

    def _spec_request(self) -> tuple[str, dict[str, Any]]:
        body = self._read_json()
        factory_id = body.get("factory_id")
        spec = body.get("specification")
        if not isinstance(factory_id, str):
            raise HarnessError("factory_id is required.")
        if isinstance(spec, str):  # raw uploaded text
            spec = self.svc.parse_json_text(spec)
        if not isinstance(spec, dict):
            raise HarnessError("specification must be a JSON object.")
        return factory_id, spec

    def _r_validate(self) -> None:
        factory_id, spec = self._spec_request()
        self._json(200, self.svc.validate(factory_id, spec))

    def _r_generate(self) -> None:
        factory_id, spec = self._spec_request()
        job = self.svc.generate(factory_id, spec, wait=False)
        self._json(202, job)

    def _r_jobs(self) -> None:
        self._json(200, {"jobs": self.svc.list_jobs()})

    def _r_job(self, job_id: str) -> None:
        self._json(200, self.svc.get_job(job_id))

    def _r_download(self, job_id: str) -> None:
        filename, data = self.svc.job_zip(job_id)
        self._send(200, data, "application/zip", {"Content-Disposition": f'attachment; filename="{filename}"'})


class _TooLarge(Exception):
    pass


# ------------------------------------------------------------------- launch
def create_server(app, host: str, port: int, token: str | None = None) -> DashboardServer:
    return DashboardServer((host, port), app, token or secrets.token_urlsafe(24))


def dashboard_url(server: DashboardServer) -> str:
    host, port = server.server_address[:2]
    shown = "localhost" if host in ("127.0.0.1", "::1") else host
    return f"http://{shown}:{port}/#token={server.token}"


def serve(app, host: str, port: int, open_browser: bool = False) -> None:
    if host not in LOOPBACK:
        sys.stderr.write("WARNING: dashboard is bound to a non-loopback address. Anyone who can reach this port "
                         "and knows the token can run factories (= execute local code). Prefer 127.0.0.1.\n")
    server = create_server(app, host, port)
    url = dashboard_url(server)
    print(f"Dashboard running. Open this URL (it contains this session's access token):\n  {url}\nCtrl+C to stop.", flush=True)
    if open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping dashboard...")
    finally:
        server.server_close()
        app.service.close()
