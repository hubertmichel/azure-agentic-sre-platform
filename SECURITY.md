# Security policy

## Supported scope

This repository is an experimental reference, not a production security product. It contains an illustrative policy evaluator, a monitoring template and a local synthetic API. The Compose binding is loopback-only; do not expose the API publicly. Fault settings are startup-only, bounded and require explicit lab mode. Do not rely on it to enforce real authorization.

## Reporting vulnerabilities

Use the repository's private vulnerability reporting feature if available (Security tab). If it is disabled, open an issue requesting a private reporting channel without including exploit details, credentials, personal data or production identifiers. Do not publish sensitive evidence in a public issue.

Include affected version, impact, minimal reproduction in a sandbox and suggested mitigation. No response-time commitment is made.

## Safe operation

Use synthetic data and a dedicated lab. Avoid broad identities and generic administrative tools. Keep credentials outside Git. Verify approval and policy independently of the model, use bounded operations and retain redacted audit evidence. Treat telemetry and external tool responses as untrusted data. The v0.3 provisioning script requires an explicit paid-lab opt-in and interactive confirmation. Review inherited access, OBO and default incident plans independently; do not enable incident routing or grant Monitoring Contributor for the read-only trial.

The v0.5 MCP server uses a single ephemeral lab bearer secret, loopback-only binding and a fixed synthetic service allowlist. It is not a production identity or authorization boundary. Never expose the development listener publicly, commit its token or attach real data. Remote deployment requires approved HTTPS, network controls, credential rotation and caller-specific authorization. See [enterprise MCP lab](docs/enterprise-mcp-lab.md).

The v0.6 control plane is loopback-only, uses four distinct shared lab secrets, and denies execution unless explicitly enabled. Protect the private SQLite directory and host; local users with direct access to the state or server secrets are outside the lab's isolation guarantees. The audit table is not tamper-proof. Never expose this listener remotely or give an agent the human approval, executor or verifier credential. No cloud execution adapter is included. See [governed remediation lab](docs/governed-remediation-lab.md).

The v0.7 hybrid simulator is loopback-only and uses separate AWS and on-premises lab tokens. The broker and upstream enforce exact provider, scope and resource tuples; the adapter disables redirects and environment proxies and rejects malformed upstream data. No live provider credentials should be used with it. Unavailable observations do not fall back to fixtures in HTTP mode. See [hybrid lab](docs/hybrid-multicloud-lab.md).

The v0.8 chaos suite permits only seven fixed synthetic scenarios and requires explicit opt-in. It changes fresh in-memory fixture state only, with cleanup on failure; no cloud credentials or external target are accepted. NRHI inputs are local reviewed records and reports are draft-only. Keep real records private; the example data is fictional. See [chaos lab](docs/chaos-reliability-lab.md).

The v0.9 assessment module reads reviewed local records and generates escaped static HTML or JSON; it does not make network calls or authorize actions. Keep observed evidence and reports private until reviewed. Missing security controls remain unverified; any reported failed control blocks the checklist. The checklist is not security certification. See [assessment lab](docs/assessment-lab.md).

Stop testing and revoke affected access if a suspected exposure occurs. Follow your organization's incident process.
