# Azure SRE Agent onboarding (v0.3)

The current monitoring template and local Contoso lab do not automatically deploy an agent. The separate [v0.3 investigation lab](agent-investigation-lab.md) provides opt-in CLI provisioning, a manual trial and evidence checks. The instructions below define a separate, optional onboarding activity. Product screens, supported regions, billing and required roles may evolve; follow the [official setup guide](https://learn.microsoft.com/en-us/azure/sre-agent/create-and-set-up).

## Before provisioning

Obtain explicit approval for agent charges, identities, connector access and the duration of the sandbox. Complete the workload and telemetry acceptance tests first. The person onboarding the agent needs appropriate resource creation and role-assignment permissions; do not grant broad privileges to the agent for convenience.

## First read-only investigation

1. Open the Azure SRE Agent onboarding experience and create an agent in the approved sandbox region and group.
2. Review every proposed identity, role assignment and connected monitoring resource. Prefer the narrowest approved resource-group scope. Avoid subscription-wide access.
3. Connect the synthetic workload's telemetry source. Verify whether the monitoring resource is for agent infrastructure or application telemetry; do not assume they are interchangeable.
4. Connect only the test repository if deployment evidence is required, using the narrowest supported credential or app installation scope.
5. Add the reviewed service contract and runbook as contextual knowledge where supported.
6. Restrict tools to inspection and queries. Inspect actual permissions and disable write paths.
7. Ask the agent to investigate a known time window and return evidence, alternatives, confidence limitations and a proposed mitigation without executing it.
8. Verify its claims against the source telemetry and record discrepancies.

Example instruction (project guidance, not security enforcement):

> Investigate the staging Orders API between the supplied UTC timestamps. Use approved read-only telemetry and release metadata. Report the affected service, baseline comparison, hypotheses, supporting and contradicting evidence, and unknowns. Propose a reversible mitigation but do not modify any resource. Stop and escalate if scope or evidence is insufficient.

## Incident response

After manual investigation passes, consider a separately approved incident source and narrowly matching test response plan. Azure Monitor alert management may require write permissions beyond the strict read-only lab; keep automatic routing disabled for v0.3. See the [disabled plan checklist](../agent/response-plans/contoso-latency.md). Explicitly select Review mode; do not rely on defaults. Check tool-level access and external execution paths independently. A review workflow is not a substitute for resource authorization.

## Evidence and acceptance

Record a redacted screenshot of scope and permissions, the incident identifier, investigation transcript, query references, independently checked findings, and confirmation that no writes occurred. Negative tests must show out-of-scope requests are not executed. Remove the agent and connector credentials when the approved evaluation ends.

Official references: [product documentation](https://learn.microsoft.com/en-us/azure/sre-agent/), [run modes](https://learn.microsoft.com/en-us/azure/sre-agent/run-modes), [incident response](https://learn.microsoft.com/en-us/azure/sre-agent/incident-response).
