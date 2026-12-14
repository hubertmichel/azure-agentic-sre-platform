# Observability and recovery verification

The Bicep foundation provides a workspace and Application Insights. v0.2 adds optional Azure Monitor OpenTelemetry export and k6 load tests. See [the lab tutorial](contoso-lab.md) and [the query files](../observability/queries/request-health.kql). Live telemetry ingestion, alert configuration and dashboards are not yet verified or installed.

## Signal contract

Collect UTC timestamps, service and environment identifiers, application version, operation correlation IDs, request duration, result code, success and dependency observations. Avoid secrets, customer identifiers and payloads. Control ingestion and retention costs. Ensure that the test workload is distinguishable from any other telemetry source.

## Request health query

Run in the Log Analytics workspace after the Orders API emits workspace-based Application Insights telemetry. Restrict the query scope to the correct application resource and replace the example timestamps with the actual trial window.

```kusto
let startTime = datetime(2026-01-01T10:00:00Z);
let endTime = datetime(2026-01-01T10:30:00Z);
AppRequests
| where TimeGenerated between (startTime .. endTime)
| where AppRoleName == "orders-api"
| where Name endswith "/orders"
| summarize Requests=sum(ItemCount),
            Failures=sumif(ItemCount, Success == false),
            P95Ms=percentilew(DurationMs, ItemCount, 95)
  by bin(TimeGenerated, 5m), AppVersion
| extend FailurePct=iff(Requests > 0, 100.0 * Failures / Requests, real(null))
| order by TimeGenerated asc
```

This example uses sampling weights. Check telemetry completeness and whether sampled data is suitable for the intended comparison. Application role names and version attributes must actually be populated by instrumentation. No rows do not mean zero errors or healthy service.

## Additional evidence

- Compare synthetic client latency and HTTP outcomes with server-side data.
- Inspect dependency duration and failure patterns; distinguish symptoms from causes.
- Compare deployment metadata with the first observed degradation.
- Check traffic levels, saturation, missing samples and clock alignment.

## Alert and recovery design

For the isolated experiment, choose a p95 threshold, minimum request count, observation window and alert suppression behavior before running trials. Document the actual Azure Monitor evaluation schedule. A possible lab threshold is p95 > 500 ms; tune against the measured baseline.

After mitigation, require sufficient traffic and consecutive healthy windows, acceptable failure rate and no dependency regression. A successful rollback command is not evidence of recovery.

References: [AppRequests schema](https://learn.microsoft.com/en-us/azure/azure-monitor/reference/tables/apprequests), [Azure Monitor logs](https://learn.microsoft.com/en-us/azure/azure-monitor/logs/log-analytics-tutorial).
