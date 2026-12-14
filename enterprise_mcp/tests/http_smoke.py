"""Exercise the actual HTTP MCP endpoint through JSON-RPC, not a mock."""
import json
import os
import time
import urllib.error
import urllib.request

URL = "http://127.0.0.1:8765/mcp"
TOKEN = os.environ["CONTOSO_MCP_TOKEN"]
EXPECTED = {"get_service", "get_configuration", "get_runbooks",
            "get_deployment_history", "get_external_observations"}


def call(method, params=None, token=TOKEN, request_id=1):
    body = {"jsonrpc": "2.0", "id": request_id, "method": method}
    if params is not None:
        body["params"] = params
    headers = {"Content-Type": "application/json",
               "Accept": "application/json, text/event-stream",
               "MCP-Protocol-Version": "2025-03-26"}
    if token is not None:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(URL, json.dumps(body).encode(), headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def main():
    for _ in range(30):
        try:
            status, _ = call("tools/list", token=None)
            break
        except (OSError, ValueError):
            time.sleep(1)
    else:
        raise RuntimeError("MCP server did not start")
    assert status == 401, status
    assert call("tools/list", token="wrong")[0] == 401
    status, init = call("initialize", {"protocolVersion": "2025-03-26",
                      "capabilities": {}, "clientInfo": {"name": "contoso-smoke", "version": "1"}})
    assert status == 200 and "result" in init, init
    status, listing = call("tools/list")
    assert status == 200, listing
    names = {t["name"] for t in listing["result"]["tools"]}
    assert names == EXPECTED, names
    status, result = call("tools/call", {"name": "get_service", "arguments": {"service_id": "orders-api"}})
    assert status == 200 and not result["result"].get("isError"), result
    assert "commerce-platform" in json.dumps(result) and "synthetic" in json.dumps(result)
    status, denied = call("tools/call", {"name": "get_service", "arguments": {"service_id": "other-tenant"}})
    assert status == 200 and denied["result"].get("isError"), denied
    print("MCP HTTP smoke: authentication, discovery, allowed read and denied scope passed")


if __name__ == "__main__":
    main()
