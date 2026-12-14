# Contoso Retail: the reference workload

Contoso Retail is a fictional e-commerce business. All test identities, transactions and incidents must be synthetic. This document describes the target system. v0.2 implements a minimal synthetic Orders API without real downstream dependencies; see the [lab tutorial](contoso-lab.md).

## Target topology

```mermaid
flowchart LR
  C[Synthetic client] --> O[Orders API]
  O --> I[Inventory service]
  O --> P[Payment simulator]
  O --> D[(PostgreSQL)]
  O --> R[(Redis)]
  O --> Q[Service Bus]
  O --> M[Application Insights]
  I --> M
  P --> M
```

The first executable increment implements Orders API, a synthetic request generator and optional telemetry export. The remaining dependencies are optional future scenarios. Use ASP.NET Core, a containerized deployment and GitHub Actions; AKS is a possible later hosting target, not a prerequisite for the initial experiment.

## Service contract

| Field | Proposed value |
|---|---|
| Service | orders-api |
| Environment | staging |
| Owner | commerce-platform |
| Availability objective | 99.95% over an agreed rolling window (illustrative) |
| Latency objective | p95 <= 500 ms (illustrative) |
| Dependency data | Synthetic only |
| Initial agent permissions | Read-only telemetry and release inspection |

The YAML in [service-context.yaml](../agent/service-context.yaml) is a project-specific documentation contract, not a native Azure SRE Agent schema. It does not grant access.

## Release and fault design

Use immutable release identifiers, record deployment timestamps in UTC and expose a laboratory-only configuration controlling artificial delay. Baseline delay is zero; the degraded revision adds 3,000 ms. Never enable fault injection in production or against real payment systems.

Acceptance criteria for v0.2 (validation pending): stable synthetic requests, verified telemetry and release metadata, reproducible degraded behavior, a known rollback path and documented cleanup. No customer data is needed.
