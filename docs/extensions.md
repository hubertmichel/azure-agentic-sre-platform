# Skills, tools and hybrid/multicloud extensions

v0.4 ships six skill definitions and six specialized agent configuration examples, with a project-local workflow manifest and offline tests. See [the multi-agent lab](multi-agent-lab.md). Native Azure configuration and live evaluation remain pending. v0.5 adds an authenticated local MCP server with five synthetic context tools and a project-local connector mapping; see [the enterprise MCP lab](enterprise-mcp-lab.md). No live Azure connector or remote hosting is deployed. v0.6 includes a separate local synthetic execution adapter; v0.7 adds a read-only federation over four synthetic provider environments, with actual loopback HTTP calls for AWS and on-premises. See [the hybrid lab](hybrid-multicloud-lab.md).

## Choose the smallest interface

A narrowly scoped operation such as get_service_health(service_id, start, end) is easier to validate than unrestricted shell access. Separate data collection from mutation. Use typed inputs, bounded time windows, explicit resource identifiers, response size limits, timeout and structured errors.

| Extension type | Proposed use |
|---|---|
| Reviewed skills/instructions | Reusable investigation knowledge |
| Specialized agent roles | Triage, diagnosis, remediation planning, verification |
| MCP or API adapter | Controlled access to external observability and service inventory |
| Deterministic execution adapter | Approved rollback or restart of a specific lab workload |
| Incident connector | Route synthetic alerts into a response workflow |

Check availability and exact configuration in the [Azure SRE Agent documentation](https://learn.microsoft.com/en-us/azure/sre-agent/). These are project integration patterns, not guarantees of native support.

## Hybrid and multicloud design

```mermaid
flowchart LR
  A[Agent] --> R[Read-only tool gateway]
  A --> P[Action proposal]
  P --> G[Policy and approval]
  G --> E[Scoped executor]
  R --> Z[Azure telemetry]
  R --> X[External telemetry]
  E --> B[Approved lab target]
```

For AWS, Google Cloud or on-premises environments, start with an independently authenticated read-only API or MCP adapter. Avoid shared administrator identities and direct access across trust zones. The integration must enforce the destination's authorization model, network rules and audit requirements. No equivalent native administration is assumed.

## Integration acceptance

Document ownership, data classification, authentication, operation schema, destination allowlist, timeout, failure behavior and revocation. Test invalid input, unauthorized target, expired approval, malicious text in tool output and unavailable dependency. Fail closed; do not silently substitute a broader tool. Never expose real secrets in tool definitions or examples.
