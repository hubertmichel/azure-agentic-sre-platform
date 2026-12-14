# v0.7 — Hybrid and multicloud operations

## Scope and implementation

The federation normalizes service inventory and health across four synthetic environments. Azure and Kubernetes use fixture-backed adapters; AWS and on-premises use the same normalized contract through a separate authenticated loopback HTTP simulator when HTTP mode is selected. This exercises an actual transport and authentication boundary, not a live AWS account or data center. No provider SDK, real cloud resource, remote endpoint or external mutation is configured.

The v0.5 MCP endpoint and v0.6 execution gateway remain unchanged. The federation is a separate read-only CLI library. The skill and connector mapping are reference artifacts; Azure SRE Agent does not yet invoke these commands.

```mermaid
flowchart LR
    A[Approved operator / future agent] --> F[Read-only federation]
    F --> AZ[Azure fixture adapter]
    F --> K[Kubernetes fixture adapter]
    F --> W[AWS HTTP adapter]
    F --> O[On-prem HTTP adapter]
    W -->|AWS-specific token| S[External provider simulator]
    O -->|On-prem-specific token| S
    F --> C[Normalized inventory and correlation]
    C --> H[Human review]
```

## Resource contract

| Provider | Exact scope | Resource | Adapter in HTTP mode |
|---|---|---|---|
| Azure | contoso-azure-lab | orders-api | Fixture |
| AWS | contoso-aws-lab | payment-api | Loopback HTTP |
| Kubernetes | contoso-k8s-lab | inventory-api | Fixture |
| On-premises | contoso-dc-lab | payment-gateway | Loopback HTTP |

All data is explicitly synthetic. Each record includes provider, scope, resource ID, kind, owner, dependencies, health state, observed UTC timestamp and a synthetic request latency. The normalizer rejects mismatched identity, unknown dependencies, invalid status, invalid time and nonfinite or out-of-range latency, and discards additional fields. Provider and resource identifiers are fixed allowlists, not arbitrary cloud identifiers.

## 1. Run offline

Python 3.11+ is sufficient; no external dependencies are required. From the repository root:

```bash
python -m hybrid.cli inventory
python -m hybrid.cli read azure contoso-azure-lab orders-api
python -m hybrid.cli correlate --at 2026-01-01T10:15:00Z
python -m unittest discover -s tests -v
```

The example date is the synthetic incident reference, not the current time. At this reference, the orders service and its AWS payment dependency are degraded; the AWS service also depends on a degraded on-premises gateway. Kubernetes inventory is healthy in the fixture. The report lists candidate dependencies, not a root cause. These are designed values, not actual operational observations.

## 2. Run authenticated external-provider mode

In a trusted local server terminal, generate distinct random tokens without printing them:

```bash
export CONTOSO_AWS_READ_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export CONTOSO_ONPREM_READ_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python -m hybrid.provider
```

The simulator binds only to 127.0.0.1:8767. In a separate trusted operator terminal, provide the same two credentials through an approved local secret mechanism. Do not distribute these tokens to an agent, print them or commit them.

```bash
python -m hybrid.cli --http inventory
python -m hybrid.cli --http correlate --at 2026-01-01T10:15:00Z
```

AWS and on-premises observations now traverse HTTP; Azure and Kubernetes remain fixture-backed. Both HTTP providers have independently scoped credentials, even though the simulator process holds both. A compromised trusted simulator or broker is outside this lab's isolation guarantees. HTTP mode never falls back to fixtures for unavailable HTTP targets.

Stop the simulator and repeat the correlation command to observe incomplete results and a nonzero exit status. Missing or stale evidence must not be interpreted as healthy. Stop the process and unset tokens after testing.

## 3. Governance and correlation

The federation permits only exact provider/scope/resource tuples. The upstream validates the provider-specific credential and exact tuple independently. Arbitrary URLs are not accepted; the local adapter uses a fixed loopback destination, disables redirects and environment proxies, limits response bytes and applies a socket timeout. The simulator rejects write methods and browser origins. Local bearer secrets and plain HTTP are not suitable for remote use.

Correlation includes only records observed no later than the reference time and within the previous ten minutes. Unknown, stale or unavailable observations make the report incomplete. A degraded service with a degraded dependency is a candidate requiring independent evidence; no causal claim or action is generated. The report may retain candidate edges among the remaining observations even when incomplete.

## 4. Future real adapters

| Environment | Proposed integration | Required independent control |
|---|---|---|
| Azure | Azure Resource Graph and Azure Monitor | Managed identity, scoped read roles |
| AWS | Resource inventory and CloudWatch | Scoped read-only IAM role, approved account/region |
| Kubernetes | Kubernetes API | Namespace-specific service account and read-only RBAC |
| On-premises | Approved monitoring/inventory API | Dedicated TLS endpoint and narrowly scoped identity |

These are architecture patterns, not shipped implementations. Each real adapter must have an explicit destination allowlist, tenant/account/namespace authorization, bounded queries, provenance, credential rotation and approved network paths. Keep observation and execution separate. A future adapter must not silently label live data as synthetic or blend the two classifications; the current federation contract is deliberately synthetic-only.

Before connecting to Azure SRE Agent, implement an independently authenticated read-only integration with per-caller scope. Do not expose the local simulator or its credentials. The [hybrid investigation skill](../agent/skills/hybrid-investigation/SKILL.md) and [mapping](../agent/connectors/hybrid-inventory.example.json) describe intended role use, not native import schemas.

## 5. Acceptance

Tests cover inventory, exact scope, adapter completeness, malformed data, unknown dependencies, time freshness, candidate-only correlation, distinct credentials, cross-provider denial, write rejection, real loopback transport and failure without fallback. CI runs the standard-library suite without cloud deployment. Live AWS, Azure, Kubernetes, on-premises and native Azure SRE Agent integration remain unverified.

The next increment will introduce controlled reliability and chaos scenarios, evidence capture and repeatable recovery checks without exposing new cloud write paths.
