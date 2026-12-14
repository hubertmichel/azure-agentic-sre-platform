# Roadmap

The project uses incremental release gates; dates are deliberately not committed.

| Version | Deliverable | Exit criteria |
|---|---|---|
| v0.1 | Architecture, monitoring IaC, policy example, docs | Local tests and static Bicep validation; document live deployment status |
| v0.2 | Minimal Contoso API and observability | Repeatable traffic, baseline and failure injection |
| v0.3 | Azure SRE Agent investigation | Validated diagnosis with read-only scope and evidence |
| v0.4 | Specialized reasoning and skills | Reviewed tool boundaries and repeatable evaluations |
| v0.5 | MCP and external context adapters | Authenticated read-only integration and negative tests |
| v0.6 | Governed remediation | Approval verification, denial, replay protection, recovery checks |
| v0.7 | Hybrid and multicloud lab | Validated synthetic HTTP provider boundary, normalized inventory and explicit trust boundaries; live external target remains a separate gate |
| v0.8 | Reliability and chaos scenarios | Repeated controlled trials, cleanup and evidence |
| v0.9 | Benchmarks and security review | Transparent cost, performance and risk results |
| v1.0 RC1 | Consolidated local reference and acceptance tooling | Local CI and reviewed candidate scope |
| v1.0 stable | Validated reference implementation | All 14 commit-bound evidence gates reviewed, including live Azure and external integration, costs and cleanup |

No milestone is a claim of completed functionality until its evidence is recorded. Keep deployment approvals separate from source-code changes.
