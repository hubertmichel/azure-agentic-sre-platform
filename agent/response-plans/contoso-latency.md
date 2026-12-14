# Contoso latency response plan — disabled by design

This document is a configuration checklist, not a native import manifest. The CLI example below creates only a disabled plan after separate approval of incident integration. Do not activate automatic incident routing for the initial read-only investigation.

| Setting | Intended value |
|---|---|
| Name | contoso-latency |
| Platform | Azure Monitor |
| Subagent | contoso-triage |
| Severity | Sev2 (warning) |
| Run mode | Review |
| Initial status | Disabled |
| Scope | Dedicated test subscription and only the lab alert |
| Actions | Evidence gathering and human-reviewed proposal; no workload writes |

Azure Monitor incident integration can update alert status and may require subscription-level Monitoring Contributor. That is broader than the core lab's read-only scope. Keep it disabled unless the separate alert workflow and its permissions are approved. Review mode does not gate every external tool. A severity filter alone is not a resource allowlist.

For a new isolated agent and only after approval of the connection, refer to the current [CLI incident setup](https://learn.microsoft.com/en-us/azure/sre-agent/get-started-cli) and [incident response tutorial](https://learn.microsoft.com/en-us/azure/sre-agent/automate-incidents). Connect the incident source separately, inspect any default plans and disable unintended automatic routing. Then, from the repository root:

```bash
az sre subagent create --resource-group "$AGENT_RG" --agent-name "$AGENT_NAME" --name contoso-triage --value '@agent/subagents/contoso-triage.json'
az sre response-plan create --resource-group "$AGENT_RG" --agent-name "$AGENT_NAME" --name contoso-latency --platform AzMonitor --subagent contoso-triage --priority Sev2 --mode review --disabled true
```

Check the actual configuration in the portal. Before any future enablement, prove the filter matches only the intended test alert or keep the plan disabled. Document the exact alert rule, separate authorization and rollback of all grants. No automatic enable command is supplied.
