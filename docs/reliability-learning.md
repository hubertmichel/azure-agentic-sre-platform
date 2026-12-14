# From incident response to continuous reliability improvement

An operational agent should reduce the need for repeated work, not merely perform the same repair faster.

## No Repeat Human Intervention (NRHI)

When the same manual intervention recurs, create an engineering improvement candidate. Classify the intervention: missing signal, missing knowledge, missing deterministic automation, architectural defect, or legitimate exceptional decision. Assign an owner, a proposed preventive change and an evidence-based acceptance criterion.

## Executable reference (v0.8)

The [chaos and reliability lab](chaos-reliability-lab.md) demonstrates incident-as-regression-test using seven synthetic scenarios and two logical recovery observations. The NRHI reporter groups explicitly reviewed records by intervention signature and distinct incident, separates synthetic from human-observed data, and emits draft prevention candidates only. It does not authenticate review labels, publish knowledge or automatically create work items.

## Two feedback loops

```mermaid
flowchart LR
  D[Detect] --> I[Investigate] --> M[Mitigate] --> V[Verify]
  V --> R[Review cause and intervention]
  R --> P[Preventive change] --> T[Regression test]
  T --> K[Reviewed knowledge]
  K --> I
```

Restoring a service is not the same as eliminating the cause of the incident. Investigate both the failure and why human intervention was required. Knowledge updates must pass review, preserve evidence and identify applicability and expiry.

## Human Governed operations

Engineers retain responsibility for the delegated scope, risk thresholds, exception handling and reliability objectives. Escalation is a valid outcome; a low intervention rate is not valuable if errors go unnoticed.

## ZeroOps

ZeroOps is an engineering ambition to remove the conditions that make repetitive operational interventions necessary. It is not a claim that operations, humans or incidents disappear.

Example: an agent repeatedly identifies an application regression. The durable improvement is a release-time latency regression test and progressive deployment guardrail, rather than granting the agent broader rollback permissions.

Track recurrence, repeat intervention rate, preventive changes completed, unsafe actions rejected and verified reliability improvements alongside time-to-restore.
