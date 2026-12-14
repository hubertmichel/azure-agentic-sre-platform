"""MCP HTTP server for an authenticated loopback-only synthetic lab."""
import hmac
import os
import re

from mcp.server.fastmcp import FastMCP
from starlette.responses import JSONResponse
import uvicorn

from enterprise_mcp import catalog

HOST = "127.0.0.1"
PORT = 8765


class BearerGate:
    """Shared lab credential; not per-user or per-role production authorization."""

    def __init__(self, app, token):
        if not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", token):
            raise ValueError("CONTOSO_MCP_TOKEN must contain 32–128 URL-safe characters")
        self.app = app
        self.expected = ("Bearer " + token).encode("ascii")

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            auth = [value for key, value in scope["headers"] if key.lower() == b"authorization"]
            if len(auth) != 1 or not hmac.compare_digest(auth[0], self.expected):
                await JSONResponse({"error": "unauthorized"}, status_code=401,
                                   headers={"WWW-Authenticate": "Bearer"})(scope, receive, send)
                return
        elif scope["type"] != "lifespan":
            return
        await self.app(scope, receive, send)


def build_server():
    server = FastMCP("contoso-enterprise-context", host=HOST, port=PORT,
                     stateless_http=True, json_response=True)
    for name in sorted(catalog.TOOLS):
        server.tool()(getattr(catalog, name))
    return server


def main():
    token = os.environ.get("CONTOSO_MCP_TOKEN", "")
    app = BearerGate(build_server().streamable_http_app(), token)
    # No public bind, no forwarded-header trust and no request-access logging.
    uvicorn.run(app, host=HOST, port=PORT, proxy_headers=False,
                access_log=False, limit_concurrency=20, timeout_keep_alive=5)


if __name__ == "__main__":
    main()
