# v0.6 — Governed remediation control plane

## Scope and status

This increment implements a local HTTP control plane, a transactional SQLite execution adapter and a separate verification client. It restores the configuration of a synthetic service named orders-api-sim from a 3,000 ms artificial delay to zero. The probe observes the actual response time of this simulated service over loopback HTTP. This is separate from the .NET Contoso Orders API and Azure resources; it does not operate a Docker daemon, execute shell commands, access cloud credentials or call Azure APIs. It is an engineering lab, not a production-ready authorization service.

The v0.5 MCP connector remains read-only. An agent may eventually submit a bounded proposal through a separately approved integration, but it must never receive approver, executor or verifier credentials. No live Azure connector or workload mutation is configured.

## Architecture

```mermaid
flowchart LR
  P[Proposer] --> G[Action gateway]
  H[Human approver] --> G
  X[Scoped executor] --> G
  V[Independent verifier client] --> G
  G --> D[(SQLite action and audit state)]
  G --> S[Synthetic workload adapter]
  S --> D
  S --> B[HTTP latency probe]
  B --> V
```

| Role | Permitted operation |
|---|---|
| Proposer | Submit an exact restoration request; inspect state |
| Approver | Review the canonical payload and digest; approve; inspect audit |
| Executor | Execute an already approved action; no approval rights |
| Verifier | Observe the probe and submit a verification record |
| All authenticated roles | Read action status and synthetic state |

The server enforces role-specific routes using four distinct bearer secrets. Roles are local test identities, not individual Entra principals. The trusted local host, server process, SQLite directory and verifier are explicit trust assumptions. No production authorization or identity federation is claimed.

## Request and approval contract

Only the exact target orders-api-sim and operation restore_baseline are accepted. The only possible change is delay_ms=0 on one degraded synthetic workload. Extra fields, unknown operations, other targets and invalid generations are denied.

The proposer supplies a UUID idempotency key and the expected generation. The server constructs the canonical payload, including policy revision, parameters, environment and maximum target count, and calculates SHA-256. An approval must refer to the exact action ID and digest. The trusted server stores the approval; an agent cannot supply an approval boolean. Proposal and approval expire 300 seconds after proposal creation. Reusing the same UUID with a different payload is rejected.

Execution is disabled by default. When explicitly enabled, it checks the stored approval, digest, expiry, policy and actual workload generation. SQLite serializes the state change, action transition and execution audit event in one transaction. Duplicate execute calls return the recorded outcome without a second mutation. Competing approved proposals for the same generation cannot both execute. This atomicity applies only to the local SQLite adapter; a future external adapter will need its own reconciliation, fencing and unknown-outcome handling.

## State model

```mermaid
stateDiagram-v2
  [*] --> proposed
  proposed --> approved: separate human role
  approved --> executed: separate executor and fresh approval
  executed --> verified: fresh independent observations
  executed --> verification_failed: threshold breached
```

Expired, unauthorized, stale or disabled requests are rejected. Expiry is enforced on transition, not represented by a background status update. An execution is never marked verified merely because the database update succeeded. The verifier takes three actual HTTP round-trip observations after execution, checks the generation and submits them under its own credential. Every sample must be below 500 ms. This is a local acceptance gate, not a p95 benchmark. The server trusts the authenticated verifier's submitted samples; stronger evidence provenance and independent monitoring are required for production.

## Run locally

Requires Python 3.11+ and no third-party packages. Use a disposable trusted workstation and separate terminals. The port is fixed at 127.0.0.1:8766. Generate four distinct random secrets and distribute each only to its intended operator via an approved local secret mechanism. A single terminal holding all four tokens is suitable only for a trusted developer's demonstration, not for proving separation between real operators.

For example, in the server terminal:

```bash
export CONTOSO_PROPOSER_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export CONTOSO_APPROVER_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export CONTOSO_EXECUTOR_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export CONTOSO_VERIFIER_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export CONTOSO_CONTROL_DIR=remediation/private
CONTOSO_ENABLE_EXECUTION=YES python -m remediation.server
```

Without the explicit YES setting, execution is denied. Do not print or commit the secrets. The server initializes a fresh database in a degraded state (generation 1, delay 3,000 ms) and preserves state across restarts. Do not delete the database while the server is running.

In the appropriate separate role terminals, set only that role's token. First observe the degraded response and inspect the state:

```bash
# Verifier
python -m remediation.client probe
# Proposer
python -m remediation.client state
python -m remediation.client propose --generation 1
```

Copy the returned action ID and digest, not credentials. The approver reviews the entire payload before deciding whether to approve; the executor is a separate actor.

```bash
# Approver
python -m remediation.client status '<action-id>'
python -m remediation.client approve '<action-id>' '<digest>'
# Executor
python -m remediation.client execute '<action-id>' '<digest>'
# Verifier
python -m remediation.client verify '<action-id>'
# Approver
python -m remediation.client audit
```

Expected behavior, not a measured result: the initial probe takes roughly three seconds, the approved transition increases generation to 2 and changes the delay to zero, and subsequent probe samples meet the local threshold. If approval expires, use a fresh proposal and review it again. A failed verification is terminal for that action and must be escalated; there is no automatic retry or second rollback. The restoration itself is the rollback to the known baseline. The lab does not reintroduce a fault through its gateway.

To stop further execution, stop the server. Restart without CONTOSO_ENABLE_EXECUTION=YES to permit review but block new execution. To repeat the scenario, stop the server and select a fresh private directory; preserve the original database for audit. Remove only disposable state after review and unset credentials. No Azure resource or paid service is needed.

## Negative scenarios and acceptance

Run:

```bash
python -m unittest discover -s tests -v
```

The remediation suite covers unknown targets/operations, extra parameters, missing approval, wrong digest, expiry, disabled execution, idempotency conflict, replay across restart, stale generation, concurrent requests, verification order and failure, invalid measurements, role separation and a live local HTTP probe. Review actual CI results before release. Local timing checks may fail on an overloaded runner; report that outcome rather than treating it as success.

## Production integration boundary

A future Azure adapter must independently authenticate callers and bind approval to immutable target, operation, parameters, version, expiry and policy. Use narrowly scoped managed identities, a protected approval store, authorization independent of the model, per-resource fencing, durable external execution receipts, replay protection, authenticated telemetry and a tamper-resistant external audit trail. The local audit table is not tamper-proof. The shared secrets and loopback HTTP are intentionally limited to this lab; they are not appropriate for remote use. No generic shell, cloud administrator identity or Docker socket should be exposed to an agent.

The v0.6 implementation demonstrates the control-plane pattern and deterministic local execution. Live Azure SRE Agent delegation, real workload rollback and externally independent verification remain separate validation gates.
