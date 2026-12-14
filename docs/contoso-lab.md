# Run the Contoso Orders API lab (v0.2)

## Scope

The first executable increment is a synthetic ASP.NET Core API on .NET 10, packaged as a Docker image. It runs locally by default. Azure Monitor OpenTelemetry export is optional. No Azure SRE Agent, AKS, payment service, database, or Azure hosting is deployed by this increment.

## Local quick start

Prerequisites: Docker with Compose v2, Python 3.11+ and optionally k6. Run from the repository root in Bash:

```bash
docker compose up -d --build
python tests/smoke_orders.py --version baseline
curl -fsS http://localhost:8080/orders
```

The port is published on loopback only. The API serves synthetic data and requires no credentials. The health endpoint verifies process availability, not service latency.

## Controlled regression

Keep the same image and vary the deployment configuration. Record the UTC time before each transition.

```bash
FAULT_LATENCY_MS=3000 APP_VERSION=degraded docker compose up -d --force-recreate
python tests/smoke_orders.py --version degraded --delay-ms 3000
```

The service adds three seconds to order requests; this does not automatically produce HTTP failures. Delay is limited to five seconds and a positive value requires LAB_MODE=true at startup. No endpoint can change the fault settings.

## Recovery

```bash
FAULT_LATENCY_MS=0 APP_VERSION=recovered docker compose up -d --force-recreate
python tests/smoke_orders.py --version recovered
docker compose down
```

This is a configuration rollback simulation, not a real application-code regression. Use identical image digests for comparison and capture the change record.

## Synthetic load

Install k6 from its official distribution. While the corresponding revision is running:

```bash
SCENARIO=baseline k6 run --summary-export=baseline.json load-tests/orders.js
SCENARIO=degraded k6 run --summary-export=degraded.json load-tests/orders.js
SCENARIO=baseline k6 run --summary-export=recovered.json load-tests/orders.js
```

Run each command during its matching phase, not after stopping the application. The degraded test deliberately expects p95 above 2.5 seconds and below 6 seconds; this is a fault-reproduction test, not a healthy SLO. The baseline uses p95 below 500 ms. Run only against your own approved synthetic lab. Five concurrent VUs are used in each phase; throughput changes with latency. For rigorous benchmarks, use a matched arrival-rate workload in later experiments.

## Optional Azure telemetry

Provision the monitoring foundation only after approving costs. Follow [deployment.md](deployment.md). Retrieve the connection string of the dedicated Application Insights resource from the Azure portal and provide it through the process environment or a local ignored .env file:

```text
APPLICATIONINSIGHTS_CONNECTION_STRING=<your-lab-connection-string>
```

Do not commit this file or print the connection string. Export may use local-auth ingestion; if organizational policy disables it, do not bypass the policy. An approved Entra-authenticated configuration is a separate task.

Start or recreate the application with the connection string available to Compose. Generate traffic for each phase, allow ingestion time, and run the [request health query](../observability/queries/request-health.kql) in the workspace scoped to the lab Application Insights resource. Confirm role name, version and operation name against actual emitted telemetry; adapt filters if necessary. The [candidate latency signal](../observability/queries/latency-signal.kql) is not an installed alert.

## Evidence and cleanup

Record commit and image ID, exact configuration, UTC phase boundaries, smoke output, k6 summaries and redacted KQL output. Separate client and server evidence and note sampling or ingestion delays. No observed metrics are supplied by the repository. Stop the containers and remove the local connection string when done; delete the dedicated Azure resource group as documented if it was created.

References: [Azure Monitor OpenTelemetry setup](https://learn.microsoft.com/en-us/azure/azure-monitor/app/opentelemetry-enable?tabs=aspnetcore), [k6](https://grafana.com/docs/k6/latest/).
