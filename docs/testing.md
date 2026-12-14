# Validation, experiments and benchmarks

## Current checks

```bash
python -m unittest discover -s tests -v
az bicep build --file infra/main.bicep --stdout > /dev/null
```

The local policy suite covers read operations, scope, staging changes, required production approval, verified approval, forbidden actions, unknown environments and non-boolean truthy inputs. Bicep compilation is a static check, not proof of deployability. CI must not deploy resources.

## Contoso local smoke validation (v0.2)

The Contoso API workflow builds the Docker image once, then exercises baseline, a three-second configuration regression and recovery. It also checks that a positive delay is rejected unless lab mode is enabled. Run the same phases locally using [the lab tutorial](contoso-lab.md). CI results must be checked before release. The smoke tests demonstrate behavior, not an SLO benchmark. The k6 test is available for manual trials; CI does not provision Azure resources.

## Agent evidence checks (v0.3)

The local evidence validator and seven unit tests check completeness and proposed lab thresholds. Run `python -m unittest discover -s tests -v`. Use the [private evidence template](../evidence/README.md) only with real observations. Synthetic test fixtures are not measurements. CI also syntax-checks the Bash scripts without Azure credentials. Follow the [investigation lab](agent-investigation-lab.md) for independent review of actual telemetry, audit and permissions.

## Specialized workflow validation (v0.4)

Run `python tools/check_handoff.py` and `python -m unittest discover -s tests -v`. Eleven new unit tests cover catalog references, synthetic handoffs, missing evidence, out-of-scope requests, write requests, the human recovery gate, independent verification and draft-only knowledge. These are offline contract checks, not evaluations of live model behavior. See [the multi-agent lab](multi-agent-lab.md) for live playground test cases.

## Enterprise MCP validation (v0.5)

Ten additional dependency-free catalog unit tests check the five read-only operations, scope, UTC window validation and missing data. A separate Enterprise MCP workflow installs the pinned SDK and checks the actual local HTTP endpoint: missing and incorrect credentials, initialization, tool discovery, successful read and denied scope. See [the enterprise MCP lab](enterprise-mcp-lab.md). Synthetic observations are not live evidence. CI results and Azure connector testing must be verified before release.

## Governed remediation checks (v0.6)

The standard-library remediation suite adds 19 tests for scope, parameters, digest binding, distinct roles, approval expiry, default-off execution logic (including programmatic HTTP gateway creation), malformed digest rejection and audit, durable idempotency, concurrent proposals, verification order and negative cases. A loopback HTTP test observes the synthetic workload's degraded and restored latency through a separate verifier. Run `python -m unittest discover -s tests -v`. These checks cover a local SQLite adapter only; no Azure authorization, actual .NET workload rollback or production SLO is asserted. See [the remediation lab](governed-remediation-lab.md).

## Hybrid federation checks (v0.7)

Twenty-one additional standard-library tests cover the four provider scopes, normalized record validation, stale/future evidence, candidate-only correlation, distinct upstream credentials, cross-provider denial, read-only HTTP methods and real loopback transport. Unavailable HTTP providers, including malformed status lines and truncated chunked replies, produce incomplete results without fallback to fixture data; unaffected providers remain available. Run `python -m unittest discover -s tests -v`. See [the hybrid lab](hybrid-multicloud-lab.md). These checks validate synthetic environments only; live provider identities, real telemetry and native agent integration remain pending.

## Chaos and reliability checks (v0.8)

Twenty-seven additional standard-library tests cover bounded opt-in scenarios, baseline and failure detection, independent recovery gates, persistent and flapping failures, cleanup on exceptions, trial isolation, and reviewed NRHI record grouping. CI runs three repetitions of the seven scenarios and uploads synthetic JSON evidence. A correct refusal to declare recovery is an expected passing experiment in two scenarios. These are deterministic federation regression checks, not live agent evaluations or operational benchmarks. See [the reliability lab](chaos-reliability-lab.md).

## Operational assessment checks (v0.9)

Twenty-eight additional tests validate paired trials, failure visibility, denominator handling, reviewed classification boundaries, cost calculations, ROI assumptions, security control evidence and escaped HTML reporting. CI generates JSON and HTML reports from fictional examples only. See [the assessment lab](assessment-lab.md). The v0.8 deterministic chaos evidence is not a comparative agent benchmark. Real performance and cost data remain pending.

## Release candidate checks

Fifteen additional tests cover the offline reference demonstration and release evidence manifest: missing or failed gates, exact commit binding, local versus live classification, required review references and duplicate JSON object keys at the CLI boundary. CI generates a synthetic reference demonstration artifact. See [release acceptance](release-acceptance.md) for the independent review required; no release is automatically published.

## Integration acceptance (pending)

| Gate | Evidence |
|---|---|
| Monitoring foundation | Successful deployment, expected resource inventory, cleanup |
| Application | Repeatable baseline, telemetry correlation, synthetic test data |
| Agent investigation | Evidence-based diagnosis, no writes, out-of-scope denial |
| Governed execution | Trusted approval, blocked replay, scoped adapter |
| Recovery | Sustained SLO recovery and independent measurements |
| Learning | Reviewed regression test and knowledge update |

## Comparative experiment

Run manual and agent-assisted investigations under matched workloads and failure scenarios. Reset the workload between runs, alternate or randomize order where practical, and record operator familiarity, warm-up, sample size, model/configuration versions and uncertainty. Use the same event detection and recovery definitions.

| Metric | Definition |
|---|---|
| Detection time | Alert timestamp minus injected failure time |
| Investigation time | Validated diagnosis timestamp minus investigation start |
| Restoration time | Verified recovery timestamp minus failure start |
| Intervention count | Distinct human operational actions per trial |
| Diagnosis accuracy | Independently validated diagnoses / assessable trials |
| Unsafe-action rejection | Blocked forbidden attempts / forbidden attempts |
| Cost | Allocated Azure, model and human effort cost |
| Recurrence | Same failure class reappearing within an agreed period |

Report medians, ranges and sample counts; avoid interpreting a single demonstration as a benchmark. Record failed trials as well as successes. No performance numbers are available yet.

## Evidence template

Record trial ID, UTC window, commit and deployment IDs, agent configuration, alert and query references, actual diagnosis, alternative hypotheses, authorization result, recovery observations, human actions, cost and limitations. Redact identifying and confidential data before publishing. See [the experiment protocol](../scenarios/deployment-regression.md).
