# Changelog

All notable project changes should be recorded here. Entries distinguish implemented artifacts from planned or unverified integrations.

## Unreleased — v0.3.0 Azure SRE Agent investigation kit

- Opt-in CLI provisioning and read-only inspection scripts for a new isolated agent.
- Scoped Reader and Monitoring Reader configuration, with Review fallback; no workload write grants.
- Diagnostic instructions, subagent example, disabled incident response plan checklist and phase-comparison KQL.
- Evidence template, local acceptance validator and seven unit tests; shell syntax checks in CI.
- English end-to-end investigation and cleanup guide.

Live Azure provisioning, telemetry, diagnosis and incident automation remain unverified. No measured results are claimed.

## v0.2.0 Contoso lab (merged source; tag not asserted)

- Minimal .NET 10 Orders API with synthetic data, health endpoint and version metadata.
- Docker image and loopback-only Compose configuration.
- Explicit lab-only latency injection, baseline/recovery smoke tests and k6 load scenarios.
- Optional Azure Monitor OpenTelemetry export and KQL examples.
- CI for container build and local fault/recovery checks; validation pending.
- English lab tutorial and updated architecture, testing and operations documentation.

No cloud hosting, live Azure telemetry, agent execution or benchmark is claimed.

## v0.1.0 foundation (merged source; tag not asserted)

- Initial monitoring Bicep template for Log Analytics and workspace-based Application Insights.
- Illustrative Python policy evaluator, service-context example and unit tests.
- English architecture, deployment, governance, observability, onboarding, extension and testing documentation.
- Deployment regression runbook, experimental protocol and incremental roadmap.

### Limitations

No live Azure deployment, workload telemetry, agent integration, remediation execution or comparative benchmark is claimed. CI validation and a reviewed merge are required before tagging a release.
