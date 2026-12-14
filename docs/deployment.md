# Deploy the monitoring foundation (v0.1 and later)

This optional lab provisions one Log Analytics workspace and one workspace-based Application Insights resource. It does not create Azure SRE Agent, AKS, a workload, alert rules or role assignments.

## Prerequisites and authorization

- Azure CLI with Bicep support, Git and Python 3.11+.
- A sandbox subscription and dedicated resource group; never reuse a production group.
- Permission to create the group and deploy the two monitoring resource types.
- Confirm provider registration, regional availability, organizational policies and estimated charges.
- Assign an owner, a spending threshold and a cleanup deadline before provisioning. Budget alerts are notifications, not a guaranteed spending cap.

## Validate without cloud deployment

From the repository root:

```bash
python -m unittest discover -s tests -v
az bicep install
az bicep build --file infra/main.bicep --stdout > /dev/null
```

## Plan and deploy (Bash)

Only proceed after approving the cost and scope. Replace the subscription placeholder and choose an unused resource group name. The example uses West Europe; select an appropriate region.

```bash
az login
az account set --subscription '<sandbox-subscription-id>'
az account show --query '{subscription:id,name:name}' -o table
RG=rg-agentic-sre-lab
LOCATION=westeurope
az group create --name "$RG" --location "$LOCATION"
az deployment group what-if --resource-group "$RG" --template-file infra/main.bicep
```

Review the plan: expect only the monitoring foundation and no broad permissions. If correct, deploy:

```bash
az deployment group create --name monitoring-foundation --resource-group "$RG" --template-file infra/main.bicep
az deployment group show --name monitoring-foundation --resource-group "$RG" --query properties.outputs
az resource list --resource-group "$RG" -o table
```

The outputs identify the workspace and Application Insights resource. Verify that the deployment succeeded and that the workspace relationship is correct. The workspace default retention is configured to 30 days, but Application Insights tables retain data for 90 days by default; verify their effective retention before ingesting telemetry. Empty telemetry is expected until a workload is instrumented.

## Cleanup

Export approved, redacted evidence first. Confirm the subscription and that the group contains only disposable lab resources; group deletion destroys its resources.

```bash
az group delete --name "$RG" --yes
az group exists --name "$RG"
```

Confirm the group no longer exists, and inspect any separately provisioned identities, external connectors, permissions or monitoring resources. Review billing afterwards. Do not assume deleting one resource group removes every external credential or role assignment.

## Further reading

- [Azure CLI](https://learn.microsoft.com/en-us/cli/azure/)
- [Bicep](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/)
- [Azure Monitor pricing](https://azure.microsoft.com/en-us/pricing/details/monitor/)
- [Azure SRE Agent documentation](https://learn.microsoft.com/en-us/azure/sre-agent/)

To send optional application telemetry from the local v0.2 lab, follow [the Contoso tutorial](contoso-lab.md). No live Azure deployment or cost measurement has been completed for this version.
