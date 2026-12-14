# Troubleshooting

| Symptom | Checks and safe response |
|---|---|
| Python import error | Run tests from repository root with Python 3.11+ |
| Bicep CLI missing | Install via Azure CLI; confirm version; rerun static build |
| Azure deployment denied | Verify correct subscription, resource-group scope, provider registration and organization policy; do not grant broad roles as a shortcut |
| Deployment plan unexpected | Stop, inspect resource types and scope, obtain approval for changes |
| No AppRequests rows | v0.1 has no workload; later check telemetry ingestion, query window, workspace and application role |
| Agent cannot access telemetry | Check the actual identity and scoped connector permission; escalate instead of bypassing controls |
| Agent diagnosis unsupported | Compare raw evidence, report uncertainty and stop remediation |
| Approval missing or expired | Deny execution; request a fresh trusted approval |
| Recovery unclear | Keep incident open; check traffic, dependency health and independent signals |
| Unexpected charges | Stop evaluation, inspect usage and remove approved disposable resources |

## Support request

Open a GitHub issue with version, environment, reproduction steps, expected and actual behavior, and sanitized error output. Do not post access tokens, connection strings, tenant details or production logs. For a suspected security issue, follow [SECURITY.md](../SECURITY.md).

For cloud cleanup, follow [deployment.md](deployment.md). Do not delete shared resources.
