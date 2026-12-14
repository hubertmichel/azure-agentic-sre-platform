# Runbook: deployment regression

Status: proposed procedure for an isolated Contoso Retail staging workload. v0.2 supports a local simulated configuration regression; see [the lab tutorial](../docs/contoso-lab.md). No agent-driven or live Azure execution has been completed.

## Trigger and preconditions

A sustained latency or failure-rate regression is detected after a release. Confirm service identity, environment, incident ownership, approved scope, trustworthy telemetry, release IDs and availability of a known healthy revision. Stop if these are missing.

## Investigation

1. Record incident ID, UTC time window and observed impact.
2. Compare request latency, failures, throughput and synthetic client data against baseline.
3. Inspect changes and deployment history; timestamp correlation is not proof of causality.
4. Check dependencies, resource pressure, traffic and telemetry gaps.
5. Record supporting and contradicting evidence for the leading hypothesis and alternatives.
6. Propose the least disruptive reversible mitigation, expected effects, risks and rollback target.

## Mitigation and verification

For the initial read-only lab, a human performs the authorized action. A future executor must validate scope and approval independently. Do not apply a change if the target or permission is uncertain. After mitigation, compare sustained latency, failure rate, throughput and dependency health against baseline. If recovery is absent or evidence incomplete, keep the incident open and escalate.

## Closure

Record the outcome and action history. Open preventive work for the regression and any repeated manual intervention. Add a reviewed test to detect recurrence; never automatically trust agent-authored knowledge. See [observability](../docs/observability.md) and [governance](../docs/governance.md).
