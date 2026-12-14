"""Separate authenticated external-provider simulator, loopback only."""
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re

from hybrid.federation import SCOPES, IDS, Denied, fixture_record

HOST = "127.0.0.1"
PORT = 8767
PROVIDERS = ("aws", "onprem")


def make_server(tokens, port=PORT):
    if (set(tokens) != set(PROVIDERS) or any(not isinstance(t, str)
            or re.fullmatch(r"[A-Za-z0-9_-]{32,128}", t) is None for t in tokens.values())
            or len(set(tokens.values())) != len(PROVIDERS)):
        raise ValueError("distinct_provider_tokens_required")
    expected = {p: ("Bearer " + t).encode("ascii") for p, t in tokens.items()}

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(3)
            super().setup()

        def log_message(self, fmt, *args):
            pass

        def reply(self, status, value):
            data = json.dumps(value, allow_nan=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if (self.headers.get_all("Host") != [f"{HOST}:{self.server.server_port}"]
                    or self.headers.get("Origin") is not None):
                return self.reply(403, {"error": "origin_denied"})
            auth = self.headers.get_all("Authorization", [])
            if len(auth) != 1:
                return self.reply(401, {"error": "unauthenticated"})
            principal = next((p for p, secret in expected.items()
                              if hmac.compare_digest(auth[0].encode("utf-8"), secret)), None)
            if principal is None:
                return self.reply(401, {"error": "unauthenticated"})
            parts = self.path.split("/")
            if len(parts) != 5 or parts[:2] != ["", "v1"] or parts[2] != principal:
                return self.reply(403, {"error": "outside_approved_scope"})
            _, _, provider, scope, rid = parts
            try:
                return self.reply(200, fixture_record(provider, scope, rid))
            except Denied:
                return self.reply(403, {"error": "outside_approved_scope"})

        def do_POST(self):
            return self.reply(405, {"error": "read_only"})

        do_PUT = do_POST
        do_PATCH = do_POST
        do_DELETE = do_POST

    server = ThreadingHTTPServer((HOST, port), Handler)
    server.daemon_threads = True
    return server


def main():
    tokens = {p: os.environ.get(f"CONTOSO_{p.upper()}_READ_TOKEN", "") for p in PROVIDERS}
    with make_server(tokens) as server:
        print(f"Synthetic provider API: http://{HOST}:{PORT}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
