import os
import sys
from email.utils import formatdate
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from lab.fixtures import SECURITY_TXT
from lab.profile import Profile
from lab.profiles import REGISTRY
from lab.replies import Headers, Reply, Request, json_reply, text_reply

MAX_BODY = 4096
ALLOWED_METHODS = "GET, HEAD, POST, OPTIONS"


def common_route(request: Request) -> Reply | None:
    if request.method in ("GET", "HEAD") and request.path == "/.well-known/security.txt":
        return text_reply(SECURITY_TXT)
    return None


def cors_headers(profile: Profile, request: Request) -> Headers:
    origin = request.headers.get("origin")
    if not profile.cors_reflect or not origin:
        return ()
    return (
        ("Access-Control-Allow-Origin", origin),
        ("Access-Control-Allow-Credentials", "true"),
        ("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS"),
        ("Access-Control-Allow-Headers", "*"),
        ("Vary", "Origin"),
    )


def build_reply(profile: Profile, request: Request) -> Reply:
    if request.method == "OPTIONS":
        return Reply(204, b"", "text/plain", (("Allow", ALLOWED_METHODS),))
    reply = profile.route(request) or common_route(request)
    if reply is not None:
        return reply
    return json_reply({"error": "No encontrado"}, status=404)


def make_handler(profile: Profile) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        timeout = 15

        def do_GET(self) -> None:
            self._handle(send_body=True)

        def do_HEAD(self) -> None:
            self._handle(send_body=False)

        def do_POST(self) -> None:
            self._handle(send_body=True)

        def do_OPTIONS(self) -> None:
            self._handle(send_body=False)

        def log_message(self, format: str, *args: object) -> None:
            return None

        def _read_body(self) -> bytes:
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = 0
            if length <= 0:
                return b""
            if length > MAX_BODY:
                self.close_connection = True
                return b""
            return self.rfile.read(length)

        def _handle(self, send_body: bool) -> None:
            path = self.path.split("?", 1)[0].split("#", 1)[0]
            request = Request(
                self.command,
                path,
                {key.lower(): value for key, value in self.headers.items()},
                self._read_body(),
            )
            reply = build_reply(profile, request)
            self._send(reply, cors_headers(profile, request), send_body)
            print(f"{self.command} {path[:200]!r} {reply.status}", flush=True)

        def _send(self, reply: Reply, extra: Headers, send_body: bool) -> None:
            self.send_response_only(reply.status)
            self.send_header("Date", formatdate(usegmt=True))
            if profile.server:
                self.send_header("Server", profile.server)
            for name, value in (*profile.headers, *extra, *reply.headers):
                self.send_header(name, value)
            self.send_header("Content-Type", reply.content_type)
            self.send_header("Content-Length", str(len(reply.body)))
            self.end_headers()
            if send_body and reply.status != 204:
                self.wfile.write(reply.body)

    return Handler


def create_server(profile: Profile, port: int, host: str = "0.0.0.0") -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), make_handler(profile))
    server.daemon_threads = True
    return server


def main() -> None:
    name = os.environ.get("LAB_PROFILE", "").strip().lower()
    profile = REGISTRY.get(name)
    if profile is None:
        options = ", ".join(sorted(REGISTRY))
        sys.exit(f"LAB_PROFILE invalido. Opciones: {options}")
    port = int(os.environ.get("PORT", "8080"))
    print(f"perfil={profile.name} puerto={port}", flush=True)
    create_server(profile, port).serve_forever()
