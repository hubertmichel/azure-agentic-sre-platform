# Quickstart — v1.0 release candidate

This is a local reference laboratory, not a fully validated Azure deployment. The components below are independent demonstrations with shared design principles; they are not an integrated autonomous production system. Start with the no-cloud path.

## 1. Prerequisites

Use Git and Python 3.11+ (CI uses 3.12). Docker with Compose is needed only for the Contoso .NET application. The MCP server additionally requires its pinned Python dependency. Azure CLI, Bicep, a sandbox subscription and a separately approved budget are needed only for optional cloud work.

```bash
git clone https://github.com/hubertmichel/azure-agentic-sre-platform.git
cd azure-agentic-sre-platform
python -m venv .venv
source .venv/bin/activate
python -m unittest discover -s tests -v
python -m tools.reference_demo --repeat 3 > synthetic-reference-demo.json
```

These commands require no Azure account, paid API, model or external endpoint. The JSON demonstration contains synthetic results: a checked agent catalog, normalized hybrid inventory and correlation, 21 fault experiments, a fictional NRHI report and a fictional comparative assessment. It is not a single end-to-end agent run.

## 2. Explore the independent labs

| Lab | Entry point | What it demonstrates |
|---|---|---|
| Contoso API | [Container lab](contoso-lab.md) | Real local HTTP latency injection and recovery |
| Specialized agents | [Multi-agent lab](multi-agent-lab.md) | Instructions, skills and offline handoffs |
| Enterprise MCP | [MCP lab](enterprise-mcp-lab.md) | Authenticated local protocol with synthetic tools |
| Governed execution | [Remediation lab](governed-remediation-lab.md) | Separate local roles, approval binding and recovery probe |
| Hybrid inventory | [Hybrid lab](hybrid-multicloud-lab.md) | Synthetic scope and authenticated loopback adapters |
| Reliability | [Chaos lab](chaos-reliability-lab.md) | Expected outcomes including rejected recovery |
| Assessment | [Assessment lab](assessment-lab.md) | Matched trial metrics, costs and security review |

For the Contoso API, follow the linked lab to build the container, generate baseline/degraded/recovered traffic, and stop the Compose services. For MCP, the remediation gateway and the external provider simulator, follow their individual token and loopback instructions; stop each process and unset credentials when finished. Do not expose the listeners remotely.

## 3. Produce an executive report

```bash
python -m assessment.cli assessment/examples/assessment.json --format html > synthetic-assessment.html
```

Open the file locally. Its example measurements are fictional. Keep all observed evidence and resulting reports private unless explicitly reviewed for publication.

## 4. Optional Azure path

Only after a distinct approval for subscription, scope, cost ceiling, owner and cleanup deadline, follow the [Azure acceptance plan](azure-acceptance.md). The monitoring foundation and agent scripts require separate validation in the selected region. Do not use the provisioning administrator as the investigation identity. No cloud writes, alert automation or autonomous remediation are enabled by this quickstart.

## 5. Release readiness

See [release acceptance](release-acceptance.md). Passing the local test suite does not establish real Azure diagnosis, external-provider isolation, measured ROI or production security. A stable release requires evidence reviewed against the exact release commit.
