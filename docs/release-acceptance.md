# Release acceptance and evidence

## Status

v1.0 RC1 consolidates the implemented local labs, reference demonstration and acceptance tooling. It is a candidate source branch, not a stable release or certification. No tag or published release is created automatically.

## Gates

| Group | Gate IDs | Required evidence |
|---|---|---|
| Local | local-unit-suite, local-contoso, local-mcp | Actual complete suite, container smoke and authenticated MCP workflow |
| Local | local-chaos, local-assessment, bicep-compile | Repeated synthetic tests, report generation and static Bicep build |
| Live | azure-deployment, azure-agent-diagnosis, azure-identity, azure-recovery | Sandbox deployment, real telemetry, native agent diagnosis, effective identity and independent recovery |
| Live | external-provider, security-review, comparative-trials, cleanup | Real external read boundary, independent control review, actual matched trials and costs, verified cleanup |

A candidate is locally ready only if every local gate is recorded as pass. A stable review is eligible only when all fourteen gates are recorded as pass for one exact commit. Missing gates are unverified and failures remain visible. Duplicate JSON object keys are rejected at every nesting level before evaluation, including conflicting pass/fail statuses. These are structural checks on supplied records, not independent evidence authentication or a release authorization.

## Review workflow

1. Select the actual candidate commit and inspect its GitHub Actions results, including the individual steps and negative tests.
2. Copy the empty example manifest outside Git or into the ignored evidence/private directory. Replace the placeholder commit with the full Git SHA.
3. For each independently reviewed gate, add a record with gate, status (pass or fail), commit, reviewer, evidence_ref and classification. Use local-ci for the six local gates; use live-observed for the eight live gates. Reviewer and evidence references are opaque identifiers; keep the evidence itself private.
4. Execute the live acceptance plan only after separate authorization. Review failed or incomplete evidence and retain the original records.
5. Run the validator, compare the manifest's commit to the intended release commit, and obtain an independent human release review. A passing validator must never create a release automatically.

```bash
python -m tools.release_readiness evidence/release-readiness.example.json
# After completing a private reviewed manifest:
python -m tools.release_readiness evidence/private/release.json --require candidate
python -m tools.release_readiness evidence/private/release.json --require stable
```

The example intentionally has no passing gates. The --require options exit nonzero when the requested gates are incomplete or failed. The checker cannot determine whether a reference points to real evidence or whether the claimed reviewer is independent. A human must verify those facts.

## Publication

Review the release commit, applicable license, documentation, unresolved security issues and exact scope of demonstrated features. Keep the candidate and stable release distinct. Do not claim real Azure performance, ROI, production security or autonomous remediation without actual supporting evidence. Only a separately authorized maintainer may create the tag or GitHub Release.
