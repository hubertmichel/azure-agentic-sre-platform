"""Loopback HTTP boundary with distinct shared secrets for four lab roles."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import os
from pathlib import Path
import re
import time

from remediation.control import ControlPlane, Rejected

ROLES = ("proposer", "approver", "executor", "verifier")
HOST = "127.0.0.1"
PORT = 8766
MAX_BODY = 4096


def validate_tokens(tokens):
    if set(tokens) != set(ROLES):
        raise ValueError("Four role tokens required")
    if any(not isinstance(t, str) or not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", t)
           for t in tokens.values()) or len(set(tokens.values())) != len(ROLES):
        raise ValueError("Use four different random URL-safe tokens (32–128 characters)")


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def make_server(control, tokens, port=PORT, stopped=False):
    validate_tokens(tokens)
    expected = {role: ("Bearer " + token).encode() for role, token in tokens.items()}

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(10)
            super().setup()

        def log_message(self, fmt, *args):
            pass  # No request bodies, credentials or arbitrary paths in logs.

        def reply(self, status, value):
            data = json.dumps(value, allow_nan=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            if status == 401:
                self.send_header("WWW-Authenticate", "Bearer")
            self.end_headers()
            self.wfile.write(data)

        def role(self):
            if (self.headers.get_all("Host") != [f"{HOST}:{self.server.server_port}"]
                    or self.headers.get("Origin") is not None):
                return None
            auth = self.headers.get_all("Authorization", [])
            if len(auth) != 1:
                return None
            for role, secret in expected.items():
                if hmac.compare_digest(auth[0].encode("utf-8"), secret):
                    return role
            return None

        def reject(self, actor, reason, status=403):
            control.record_rejection(actor, reason)
            self.reply(status, {"error": reason})

        def body(self):
            if self.headers.get("Transfer-Encoding") is not None:
                raise Rejected("invalid_body")
            lengths = self.headers.get_all("Content-Length", [])
            if len(lengths) != 1 or self.headers.get_content_type() != "application/json":
                raise Rejected("invalid_body")
            try:
                length = int(lengths[0])
                if not 1 <= length <= MAX_BODY:
                    raise ValueError()
                raw = self.rfile.read(length)
                if len(raw) != length:
                    raise ValueError()
                return json.loads(raw, object_pairs_hook=no_duplicates,
                                  parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
            except (ValueError, UnicodeError, RecursionError):
                raise Rejected("invalid_body") from None

        def do_GET(self):
            role = self.role()
            if role is None:
                return self.reject("anonymous", "unauthenticated", 401)
            try:
                if self.path == "/state":
                    return self.reply(200, control.state())
                if self.path == "/audit" and role == "approver":
                    return self.reply(200, control.audit_events())
                if self.path == "/probe" and role == "verifier":
                    state = control.state()
                    time.sleep(state["delay_ms"] / 1000)
                    return self.reply(200, {"generation": state["generation"],
                                            "classification": "synthetic-local"})
                if self.path.startswith("/actions/"):
                    return self.reply(200, control.get(self.path.removeprefix("/actions/")))
                return self.reject(role, "route_or_role_denied")
            except Rejected as exc:
                return self.reject(role, str(exc))

        def do_POST(self):
            role = self.role()
            if role is None:
                return self.reject("anonymous", "unauthenticated", 401)
            routes = {"/propose": ("proposer", control.propose),
                      "/approve": ("approver", control.approve),
                      "/execute": ("executor", lambda body: control.execute(body, stopped=stopped)),
                      "/verify": ("verifier", control.verify)}
            if self.path not in routes or routes[self.path][0] != role:
                return self.reject(role, "route_or_role_denied")
            try:
                return self.reply(200, routes[self.path][1](self.body()))
            except Rejected as exc:
                return self.reject(role, str(exc))

    server = ThreadingHTTPServer((HOST, port), Handler)
    server.daemon_threads = True
    return server


def main():
    tokens = {role: os.environ.get(f"CONTOSO_{role.upper()}_TOKEN", "") for role in ROLES}
    validate_tokens(tokens)
    os.umask(0o077)
    directory = Path(os.environ.get("CONTOSO_CONTROL_DIR", "remediation/private"))
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    control = ControlPlane(directory / "control.sqlite3")
    stopped = os.environ.get("CONTOSO_ENABLE_EXECUTION") != "YES"
    with make_server(control, tokens, stopped=stopped) as server:
        print(f"Local synthetic control plane: http://{HOST}:{PORT}; execution enabled: {not stopped}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
