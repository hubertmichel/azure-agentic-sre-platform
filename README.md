# Azure Agentic SRE Platform

> Planète IT · Reference architecture and incremental engineering lab · v1.0.0-rc.1 candidate

Build a governed agentic Site Reliability Engineering platform with Azure SRE Agent, observability, independently enforced operational policies, and continuous reliability improvement. The fictional Contoso Retail workload provides a reproducible setting for exploring the transition from **Human Operated** to **Human Governed** operations.

## What is available today?

| Capability | Status |
|---|---|
| Monitoring foundation (Log Analytics and Application Insights) | Bicep template; Azure deployment not yet verified |
| Local authorization decision example | Python implementation and unit tests |
| Service context contract | Illustrative YAML |
| Contoso Orders API, Docker, smoke and load tests | Implemented; CI and live telemetry verification pending |
| Azure SRE Agent provisioning and read-only investigation kit | Scripts and documentation available; live trial pending |
| Specialized agents and skills | Six role configurations, six skills and offline handoff tests; live configuration pending |
| Enterprise MCP context | Five read-only synthetic tools, bearer-authenticated loopback server and test suite; Azure connection pending |
| Governed remediation | Local synthetic control plane, separate roles, durable approval, atomic execution and independent probe; CI and Azure integration pending |
| Incident automation | Disabled-plan example only; separate approval required |
| Hybrid and multicloud integration | Four synthetic provider adapters, authenticated loopback transport for AWS/on-premises, normalized inventory and correlation; live provider integration pending |
| Chaos engineering and reliability learning | Seven bounded synthetic scenarios, repeated suite, recovery checks and NRHI reporting; no live agent evaluation |
| Operational assessment | Matched-trial benchmark engine, cost and ROI scenarios, NRHI and governance indicators, security checklist and static dashboard; measured Azure results pending |

This is an independent community project, not an official Microsoft product. No endorsement is implied. Do not deploy it to production.

## Start here

Follow the [unified quickstart](docs/quickstart.md) for a no-cloud demonstration, independent local labs and the optional approved Azure acceptance path. See [release acceptance](docs/release-acceptance.md) for the distinction between local candidate readiness and stable validation. This is candidate source, not a published stable release.

Requires Python 3.11+ for the local example. No Azure account is needed for these tests.

```bash
git clone https://github.com/hubertmichel/azure-agentic-sre-platform.git
cd azure-agentic-sre-platform
python -m unittest discover -s tests -v
```

Run the synthetic API locally with Docker Compose (no Azure account required):

```bash
docker compose up -d --build
python tests/smoke_orders.py --version baseline
docker compose down
```

See the [Contoso lab tutorial](docs/contoso-lab.md) for controlled degradation, recovery and optional telemetry export.

For the optional cloud foundation, follow the [deployment guide](docs/deployment.md). Azure resources can incur charges. The template creates neither an agent nor a workload. No cloud deployment is initiated by the CI workflow. To prepare the optional v0.3 agent trial, see the [first investigation lab](docs/agent-investigation-lab.md); provisioning requires separate explicit approval.

For the optional local MCP server, follow the [enterprise MCP lab](docs/enterprise-mcp-lab.md). This exposes only synthetic context, requires a lab bearer token and binds to loopback. A remote connector requires separately approved hosting and network controls.

For local controlled execution, see the [governed remediation lab](docs/governed-remediation-lab.md). The action gateway restores only a separate synthetic workload, requires independent role credentials and is disabled for execution by default. It does not modify Azure or the Contoso .NET workload.

For the read-only hybrid inventory and cross-environment correlation lab, see [hybrid and multicloud operations](docs/hybrid-multicloud-lab.md). The current adapters use synthetic data only, and the optional external-provider simulator binds to loopback.

Run the [chaos and reliability lab](docs/chaos-reliability-lab.md) to exercise seven in-memory fault scenarios against the federation and generate synthetic evidence. The opt-in suite requires no cloud credentials or external target.

Use the [assessment lab](docs/assessment-lab.md) to compare reviewed traditional and agent-assisted trial records, including failed outcomes, and generate a local JSON or HTML report. Example records are fictional; no live performance or savings claim is made.

## Documentation

| Guide | Purpose |
|---|---|
| [Unified quickstart](docs/quickstart.md) | Reproducible local reference demonstration |
| [Azure acceptance plan](docs/azure-acceptance.md) | Approved live investigation and cleanup (not yet executed) |
| [Release acceptance](docs/release-acceptance.md) | Commit-bound local and live evidence gates |
| [Architecture](docs/architecture.md) | Components, trust boundaries, data flows and decisions |
| [Deployment](docs/deployment.md) | Sandbox prerequisites, Bicep, cost and cleanup |
| [Contoso Retail](docs/contoso-retail.md) | Target workload and service objectives |
| [Contoso lab](docs/contoso-lab.md) | Run baseline, degradation, recovery and optional Azure telemetry |
| [Azure SRE Agent onboarding](docs/agent-onboarding.md) | Read-only first investigation |
| [Agent investigation lab](docs/agent-investigation-lab.md) | Provisioning, scoped access, diagnosis and evidence |
| [Observability](docs/observability.md) | Telemetry, KQL and verification |
| [Governance](docs/governance.md) | Policy, approval and execution model |
| [Extensions](docs/extensions.md) | Skills, MCP and hybrid integrations |
| [Multi-agent lab](docs/multi-agent-lab.md) | Role specialization, skills, human gates and NRHI evaluation |
| [Enterprise MCP lab](docs/enterprise-mcp-lab.md) | Read-only context server, authentication and connector setup |
| [Governed remediation lab](docs/governed-remediation-lab.md) | Bound approvals, idempotent execution, verification and audit |
| [Hybrid and multicloud lab](docs/hybrid-multicloud-lab.md) | Provider scope, normalized inventory, HTTP transport and cross-environment correlation |
| [Reliability learning](docs/reliability-learning.md) | NRHI and ZeroOps |
| [Chaos and reliability lab](docs/chaos-reliability-lab.md) | Controlled scenarios, recovery gates, regression tests and NRHI reports |
| [Testing and benchmarks](docs/testing.md) | Validation and evidence collection |
| [Assessment lab](docs/assessment-lab.md) | Paired benchmarks, cost scenarios, NRHI metrics and security checklist |
| [Troubleshooting](docs/troubleshooting.md) | Common failure modes |
| [Roadmap](ROADMAP.md) | Incremental milestones and release gates |
| [Deployment regression runbook](runbooks/deployment-regression.md) | Investigation and recovery |
| [Experiment protocol](scenarios/deployment-regression.md) | Reproducible future lab |
| [Contributing](CONTRIBUTING.md) / [Security](SECURITY.md) | Collaboration and disclosure |
| [Changelog](CHANGELOG.md) | Change history |

**Core principle:** the agent operates, the human governs, the enterprise learns.

See the [official Azure SRE Agent documentation](https://learn.microsoft.com/en-us/azure/sre-agent/) for the current product behavior, prerequisites and availability. Repository designs are identified separately from native Microsoft features.
