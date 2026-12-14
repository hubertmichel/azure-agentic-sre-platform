# v0.8 — Chaos engineering and reliability learning

## Scope

This increment adds a bounded, deterministic synthetic fault-injection harness over the actual v0.7 federation logic, a scenario catalog, machine-readable trial evidence, a repeated-suite runner and a reviewed No Repeat Human Intervention (NRHI) report. It does not inject network faults, modify the .NET workload, use the v0.6 execution gateway, contact Azure or invoke an LLM. Every fault is limited to a fresh in-memory copy of the synthetic provider fixture. No external targets or credentials can be supplied.

```mermaid
flowchart LR
  C[Scenario catalog] --> B[Baseline observation]
  B --> F[Local fault injection]
  F --> D[Federation and diagnosis candidates]
  D --> R[Fault removal / simulated recovery]
  R --> V[Two logical recovery observations]
  V --> E[Evidence and expected-outcome gate]
  E --> H[Human review]
  I[Reviewed intervention records] --> N[NRHI repeat report]
  N --> H
  H --> T[Draft preventive change and regression test]
```

## Scenario catalog

| Scenario | Injected condition | Expected result |
|---|---|---|
| dependency-latency | Degraded Azure/AWS/on-premises latency | Dependency candidates; no causal claim; verified recovery |
| provider-outage | AWS observation unavailable | Incomplete diagnosis; verified recovery |
| stale-telemetry | On-premises observation older than 10 minutes | Incomplete diagnosis; verified recovery |
| malformed-identity | AWS response with incorrect scope | Rejected observation; verified recovery |
| unknown-health | Kubernetes status unknown | Incomplete diagnosis; verified recovery |
| persistent-outage | AWS remains unavailable in both recovery checks | Verification failed |
| flapping-recovery | AWS recovers then becomes unavailable | Verification failed |

The last two scenarios pass as experiments only if recovery is correctly rejected. A passed experiment is not the same as a successful restoration.

## Run locally

From the repository root, Python 3.11+ is sufficient:

```bash
python -m reliability.cli catalog
python -m reliability.cli run dependency-latency --allow-local-faults
python -m reliability.cli suite --repeat 3 --allow-local-faults > synthetic-chaos-report.json
python -m unittest discover -s tests -v
```

Explicit opt-in is mandatory. The suite runs 1–10 repetitions of the seven fixed scenarios. The local process uses no real provider credentials, shell execution or network access. Each trial starts from an independent healthy fixture, injects a bounded condition, observes the federation response, evaluates two separate logical recovery observations and clears its state in a finally block. Logical observation timestamps are synthetic, not actual elapsed time. The gate checks complete inventory, provider identity, freshness, health status and a per-record latency below 500 ms. This is not a measured SLO.

Each result records a UUID, actual execution timestamps, synthetic baseline/fault/recovery reports, expected and actual recovery checks, experiment result and cleanup. Human intervention counts remain null and agent evaluation is explicitly not_run. Do not interpret these fields as a measured reduction in human effort or evidence of live agent reliability.

The CLI exits nonzero if behavior differs from the expected experiment outcome. Expected negative recovery tests can exit successfully because the refusal is the expected behavior. Inspect recovery_status separately.

## Incident as a regression test

After a real incident has been independently reviewed, define the failure mode, the original conditions, the expected detection behavior, safe recovery criteria and a negative scenario that must not falsely declare recovery. Create a test before changing policy or automation. Use the same evidence contract before and after the preventive change. The scenario catalog provides examples of this pattern; it does not automatically ingest incident reports.

## NRHI registry and reporting

The registry report groups reviewed intervention records by classification, service, action key, category and owner. Exact duplicates are ignored; conflicting intervention IDs are rejected. Multiple interventions within the same incident do not count as incident recurrence. Repeated incidents produce draft prevention candidates, except legitimate exceptions, which remain visible but are not automatically proposed for automation.

```bash
python -m reliability.cli nrhi reliability/examples/interventions.json
```

The example is explicitly fictional. For a real private review, supply a local JSON list with the same fields, a unique intervention ID, opaque incident/evidence references, a reviewed category and classification human-observed. The review_status must be human-reviewed. Do not include raw logs, secrets, customer data or URLs in these records. The accepted categories are missing_signal, missing_knowledge, missing_automation, design_defect and legitimate_exception.

The tool validates the record format and review label, not the authenticity of review or evidence. It does not create tickets or publish knowledge. The human reviewer must verify the underlying evidence and decide whether the intervention should be prevented, automated, redesigned or retained as an exception. No synthetic examples are mixed with observed records.

## Evaluation and next steps

The CI suite generates a synthetic evidence artifact from three repetitions. It is an executable regression test, not a performance benchmark or evaluation of a deployed Azure SRE Agent. Native agent testing must separately capture model/configuration versions, real tool calls, accepted and denied actions, independent telemetry, actual human interventions, costs and unsuccessful trials.

v0.9 will add comparative measurement and security review. A real Azure or external chaos experiment requires separate approval of scope, isolation, cost, stop conditions, cleanup and evidence collection; this repository does not enable such experiments.
