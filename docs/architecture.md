# Reference architecture

## Scope and drivers

The platform aims to shorten evidence gathering, constrain operational delegation and turn repeated interventions into reliability improvements. v0.2 adds a minimal local Orders API, optional telemetry export and synthetic load tests to the monitoring IaC and policy example. v0.3 adds an opt-in agent provisioning and investigation kit; live agent integration remains unverified. The diagram remains a target design, including planned execution integrations.

```mermaid
flowchart TB
  W[Contoso workload] --> O[Telemetry and alerts]
  O --> A[Azure SRE Agent]
  K[Reviewed service context and deployment history] --> A
  A --> T[Triage and diagnosis]
  T --> P[Action proposal]
  P --> G{Independent policy and approval}
  G -->|Denied or uncertain| H[Human SRE]
  H -->|Verified approval| G
  G -->|Authorized| E[Scoped execution adapter]
  E --> W
  O --> V[Independent recovery checks]
  V --> L[Incident evidence and preventive changes]
  L --> K
```

| Layer | Responsibility | Current status |
|---|---|---|
| Workload | Orders API, dependencies and synthetic traffic | Minimal API and load test implemented; other dependencies planned |
| Observability | Workspace-based Application Insights and Log Analytics | Template and optional application export available; live ingestion unverified |
| Reasoning | Evidence-driven investigation and hypotheses | v0.3 provisioning and diagnostic instructions; live trial pending |
| Operational context | Service contract, reviewed runbooks, release records | Example contract and runbook |
| Execution | Narrow, authenticated operations | Planned |
| Control | Resource scope, identity, authorization, approval and audit | Local policy illustration only |
| Verification | Independent health observations | Local smoke tests and KQL examples; agent verification planned |
| Learning | Reviewed knowledge and prevention work | Process design |

## Trust boundaries

- Workload telemetry and retrieved documents are untrusted inputs; they do not grant permissions.
- The reasoning component can request an action but cannot authorize it.
- A trusted executor validates authenticated identity, scope, parameters and policy against the actual target, then records the result.
- Verification uses read-only telemetry, not the executor's success flag alone.
- Operational knowledge is promoted only after review.

## Incident lifecycle

1. Receive an event and identify service ownership and scope.
2. Collect evidence with timestamps and known data limitations.
3. Rank hypotheses, including contradictory evidence.
4. Propose a reversible mitigation and identify preconditions.
5. Apply independent policy; ask for approval or stop if required.
6. Execute through a narrowly scoped adapter.
7. Verify sustained recovery against the agreed service objectives.
8. Preserve a redacted audit trail and create preventive engineering work.

The triage, diagnostic, remediation and verification roles are logical design responsibilities. They do not imply that Azure automatically deploys four separate agents. Start with one read-only workflow and introduce specialization only after testing.

## Architectural decisions

| Decision | Rationale | Trade-off |
|---|---|---|
| Separate reasoning and enforcement | Reduce model-driven authorization errors | More integration work |
| Read-only first | Learn safely | No autonomous repair initially |
| Version-control operational knowledge | Reviewable, reproducible changes | Requires ownership |
| Prefer narrow tools to generic shell access | Reduce blast radius | Tool catalog maintenance |
| Verify service recovery independently | Avoid false resolution | Additional observation time |
| Use a dedicated sandbox | Limit exposure and cost | Less representative than production |

## Non-goals

This project does not promise zero incidents, unrestricted autonomous administration, uniform cross-cloud capabilities, or a replacement for existing SRE practices. It is not a production-ready security boundary.

See [governance](governance.md) and [extensions](extensions.md).
