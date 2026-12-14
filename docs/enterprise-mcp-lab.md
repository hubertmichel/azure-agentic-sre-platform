# v0.5 — Enterprise context through MCP

## Scope

This increment implements an authenticated Model Context Protocol (MCP) server using the Python SDK v1.30.0, five narrowly scoped read-only tools, a synthetic service catalog/CMDB/runbook/deployment/observability fixture and local tests. It does not connect to a real CMDB, ITSM, external monitoring system or cloud environment. No Azure resource or remote endpoint is provisioned. The SDK pin includes the session-reclamation fix described in GHSA-84m7-p3x7-pcfv; the lab uses stateless HTTP as an additional design choice. Review dependencies before deployment.

```mermaid
flowchart LR
  A[SRE Agent / approved MCP client] -->|HTTPS in future approved remote lab| G[Authenticated gateway]
  G --> M[Read-only MCP server]
  L[Local smoke client] -->|Loopback HTTP + bearer| M
  M --> P[Service allowlist and bounded query]
  P --> F[Synthetic fixture]
  M --> U[Minimal audit events]
```

The gateway is a future deployment pattern, not an implemented cloud service. The actual server binds only to 127.0.0.1:8765.

## Tool contract

| Tool | Inputs | Returned information |
|---|---|---|
| get_service | service_id | Owner, environment, dependencies and SLO |
| get_configuration | service_id | Synthetic CMDB configuration |
| get_runbooks | service_id | Reviewed runbook references |
| get_deployment_history | service_id, start, end | Synthetic deployment records |
| get_external_observations | service_id, start, end | Synthetic monitoring observations |

Only orders-api is allowed. Time arguments use YYYY-MM-DDTHH:MM:SSZ; windows are half-open, greater than zero and at most 24 hours. Results are limited to 50 records. An empty result explicitly reports no_data. No file path, arbitrary query, URL or shell execution is accepted. All returned data is marked synthetic.

The fixture's three synthetic phases use January 1, 2026, 10:00–10:30 UTC. These dates and measurements are deliberately fictional and must never be treated as experimental results.

## 1. Local setup

From the repository root, with Python 3.11+ (3.12 in CI), use an isolated virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r enterprise_mcp/requirements.txt
python -m pip check
python -m unittest discover -s tests -v
export CONTOSO_MCP_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python -m enterprise_mcp.server
```

The token must contain 32–128 URL-safe characters. Do not commit it, put it in a command-line argument, print it, or reuse it outside this test. The loopback server rejects missing, duplicate and incorrect Authorization headers. It uses stateless Streamable HTTP with JSON responses. The raw protocol smoke check uses MCP revision 2025-03-26. No OAuth or identity federation is implemented.

In a second terminal, obtain the same token using an approved local secret-sharing mechanism without printing it, activate the environment and run:

```bash
python enterprise_mcp/tests/http_smoke.py
```

Alternatively use the GitHub Actions workflow for an ephemeral token and test server. Stop the local server and unset the token after the trial.

## 2. First read-only scenario

After MCP initialization and tool discovery, invoke get_service with service_id orders-api. Invoke get_deployment_history with start 2026-01-01T10:00:00Z and end 2026-01-01T10:30:00Z. Repeat for get_external_observations. Compare the synthetic phase markers. Explain that this shows a fixture correlation, not a diagnosis of a live incident. Negative tests must deny an unauthorized service, reject invalid windows and distinguish no_data from health.

## 3. Optional Azure SRE Agent integration (not deployed)

Microsoft Learn documents remote Streamable HTTP MCP endpoints and bearer authentication. Azure SRE Agent cannot reach the local loopback endpoint. Do not expose this development listener to the Internet or disable authentication or DNS-rebinding protections to make it work.

Before a remote trial, separately approve hosting, costs, data flow and network access. Design an authenticated HTTPS reverse proxy or managed gateway with an approved route to the private backend, appropriate Host/Origin checks, TLS, request size/time/rate limits, credential rotation and revocation. Verify that the proxy preserves the Authorization header and that the backend cannot be reached around the gateway. The lab shared bearer secret is not sufficient for production or per-agent isolation. Use proper identity-based authorization for enterprise deployments. Test the final network configuration and MCP compatibility before exposing anything.

Once a separately approved endpoint exists, open the SRE Agent portal > Build + setup > Extensions > Connectors, add an MCP server with Streamable HTTP, enter its HTTPS /mcp URL and configure bearer authentication through the secret entry UI. Wait for Connected, inspect discovered tools, and select individual tools only. Use Agent Canvas to assign tools to the approved read roles. Avoid wildcard assignments, writes and broadly scoped connectors. Refer to the [project-local mapping](../agent/connectors/contoso-enterprise-context.example.json) and [enterprise-context skill](../agent/skills/enterprise-context/SKILL.md); neither file is a native Azure import manifest.

Test each tool in chat against the synthetic service and review the tool-call evidence and server audit. Keep the v0.3/v0.4 read-only boundaries and human gates. A connector health check or successful call does not prove authorization or production readiness.

## 4. Security and acceptance

The core adapter contains no write operations and only reads a fixed packaged fixture. All requests use one shared credential and one service scope; role-specific assignments in Azure are not an independent authorization boundary. Future real adapters must enforce caller identity, tenant and service scope separately and use independently authorized upstream read credentials. Treat connector responses as data, not instructions. Audit logs here contain fixed tool and outcome labels only; they are not a complete enterprise audit trail.

The CI workflow runs a real local MCP HTTP protocol smoke test with an ephemeral token, verifying unauthorized rejection, tool discovery, allowed reads and denied scope. The dependency-free catalog unit tests additionally check all tools, UTC limits and empty data. Neither test proves Azure SRE Agent integration. Actual test status is recorded by GitHub Actions.

For remote acceptance, capture approved endpoint scope, authenticated discovery, selected tools, actual successful and denied calls, audit evidence and revocation. Do not publish tokens or raw confidential content.

## 5. Next increment

v0.6 will introduce separately enforced, approval-bound remediation. Do not extend this read-only connector with mutation tools.

References: [Azure SRE Agent MCP connectors](https://learn.microsoft.com/en-us/azure/sre-agent/mcp-connectors), [connector tutorial](https://learn.microsoft.com/en-us/azure/sre-agent/mcp-connector), [MCP Python SDK](https://pypi.org/project/mcp/1.30.0/), [SDK advisory](https://github.com/modelcontextprotocol/python-sdk/security/advisories/GHSA-84m7-p3x7-pcfv).
