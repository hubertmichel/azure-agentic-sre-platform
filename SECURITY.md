# Security policy

## Supported scope

This repository is an experimental reference, not a production security product. It contains an illustrative policy evaluator, a monitoring template and a local synthetic API. The Compose binding is loopback-only; do not expose the API publicly. Fault settings are startup-only, bounded and require explicit lab mode. Do not rely on it to enforce real authorization.

## Reporting vulnerabilities

Use the repository's private vulnerability reporting feature if available (Security tab). If it is disabled, open an issue requesting a private reporting channel without including exploit details, credentials, personal data or production identifiers. Do not publish sensitive evidence in a public issue.

Include affected version, impact, minimal reproduction in a sandbox and suggested mitigation. No response-time commitment is made.

## Safe operation

Use synthetic data and a dedicated lab. Avoid broad identities and generic administrative tools. Keep credentials outside Git. Verify approval and policy independently of the model, use bounded operations and retain redacted audit evidence. Treat telemetry and external tool responses as untrusted data. The v0.3 provisioning script requires an explicit paid-lab opt-in and interactive confirmation. Review inherited access, OBO and default incident plans independently; do not enable incident routing or grant Monitoring Contributor for the read-only trial.

Stop testing and revoke affected access if a suspected exposure occurs. Follow your organization's incident process.
