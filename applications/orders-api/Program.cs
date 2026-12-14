using Azure.Monitor.OpenTelemetry.AspNetCore;
using OpenTelemetry.Resources;
using System.Diagnostics;

var builder = WebApplication.CreateBuilder(args);
var config = builder.Configuration;
var version = config["APP_VERSION"] ?? "v0.2-local";
var labEnabled = config.GetValue<bool>("LAB_MODE");
var delayMs = config.GetValue<int>("FAULT_LATENCY_MS");
if (delayMs < 0 || delayMs > 5000 || (delayMs > 0 && !labEnabled))
    throw new InvalidOperationException("FAULT_LATENCY_MS must be 0–5000 and requires LAB_MODE=true when nonzero.");

var connection = config["APPLICATIONINSIGHTS_CONNECTION_STRING"];
if (!string.IsNullOrWhiteSpace(connection))
{
    builder.Services.AddOpenTelemetry()
        .ConfigureResource(resource => resource.AddService("orders-api", serviceVersion: version))
        .UseAzureMonitor(options => options.ConnectionString = connection);
}

var app = builder.Build();
app.MapGet("/healthz", () => Results.Ok(new { status = "ok", version }));
app.MapGet("/orders", async (CancellationToken cancellationToken) =>
{
    var timer = Stopwatch.StartNew();
    if (delayMs > 0)
        await Task.Delay(delayMs, cancellationToken);

    app.Logger.LogInformation("Synthetic orders request completed for {AppVersion} in {ElapsedMs} ms",
        version, timer.ElapsedMilliseconds);
    return Results.Ok(new
    {
        status = "ok",
        version,
        orders = new[] { new { id = "synthetic-001", state = "confirmed" } }
    });
});
app.Run();
