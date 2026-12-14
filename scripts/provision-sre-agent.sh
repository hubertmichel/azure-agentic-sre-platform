#!/usr/bin/env bash
# Explicitly approved sandbox creation only. Never called by CI.
set -euo pipefail
: "${SUBSCRIPTION_ID:?Set the approved sandbox subscription ID}"
: "${AGENT_RG:?Set the dedicated existing agent resource group}"
: "${TARGET_RG:?Set the dedicated existing monitoring resource group}"
: "${AGENT_NAME:?Set a new agent name}"
: "${LOCATION:?Set a supported region}"
[[ "${APPROVE_PAID_LAB:-}" == "YES" ]] || { echo "No changes made: APPROVE_PAID_LAB=YES is required." >&2; exit 1; }
[[ "$AGENT_RG" != "$TARGET_RG" ]] || { echo "Use separate agent and target groups." >&2; exit 1; }
[[ "$AGENT_NAME" =~ ^[A-Za-z][-A-Za-z0-9]{0,30}[A-Za-z0-9]$ ]] || { echo "Invalid agent name." >&2; exit 1; }
az sre version
az account set --subscription "$SUBSCRIPTION_ID"
[[ "$(az account show --query id -o tsv)" == "$SUBSCRIPTION_ID" ]]
az group show --name "$AGENT_RG" --query id -o tsv
TARGET_SCOPE="$(az group show --name "$TARGET_RG" --query id -o tsv)"
[[ -n "$TARGET_SCOPE" ]]
# A failed lookup is not evidence that an agent is absent.
COUNT="$(az resource list --resource-group "$AGENT_RG" --resource-type Microsoft.App/agents --query "length([?name=='$AGENT_NAME'])" -o tsv)"
[[ "$COUNT" == "0" ]] || { echo "Agent already exists; refusing to overwrite." >&2; exit 1; }
echo "Review both groups, billing and cleanup deadline before confirming."
printf 'Subscription: %s\nAgent: %s/%s\nTarget: %s\nRegion: %s\n' "$SUBSCRIPTION_ID" "$AGENT_RG" "$AGENT_NAME" "$TARGET_SCOPE" "$LOCATION"
read -r -p "Type CREATE to proceed: " confirmation
[[ "$confirmation" == CREATE ]] || exit 1
# Official SRE CLI preview workflow; inspect help after installing the extension.
az sre agent create --resource-group "$AGENT_RG" --name "$AGENT_NAME" --location "$LOCATION" --grant-access-to-me admin
[[ "$(az sre agent show --resource-group "$AGENT_RG" --name "$AGENT_NAME" --query properties.provisioningState -o tsv)" == Succeeded ]]
COUNT="$(az sre identity show --resource-group "$AGENT_RG" --agent-name "$AGENT_NAME" --query 'length(keys(userAssignedIdentities))' -o tsv)"
[[ "$COUNT" == 1 ]] || { echo "Unexpected identities. Stop and inspect partial deployment." >&2; exit 1; }
IDENTITY_ID="$(az sre identity show --resource-group "$AGENT_RG" --agent-name "$AGENT_NAME" --query 'keys(userAssignedIdentities)[0]' -o tsv)"
[[ -n "$IDENTITY_ID" ]]
# Explicit roles avoid the CLI's broader default grant.
az sre managed-resource grant --resource-group "$AGENT_RG" --agent-name "$AGENT_NAME" --identity "$IDENTITY_ID" --scope "$TARGET_SCOPE" --roles Reader "Monitoring Reader"
az sre agent update --resource-group "$AGENT_RG" --name "$AGENT_NAME" --knowledge-graph-configuration "{identity:$IDENTITY_ID,managed-resources:[$TARGET_SCOPE]}" --action-configuration "{identity:$IDENTITY_ID,mode:Review}"
az sre agent show --resource-group "$AGENT_RG" --name "$AGENT_NAME" --query '{knowledgeGraph:properties.knowledgeGraphConfiguration,action:properties.actionConfiguration}' -o json
az sre managed-resource list --resource-group "$AGENT_RG" --agent-name "$AGENT_NAME" --identity "$IDENTITY_ID" -o table
printf 'Agent identity: %s\nReview effective permissions, inherited grants, OBO and default incident plans before opening chat.\n' "$IDENTITY_ID"
echo "If any operation failed, inspect partial resources and follow the cleanup guide. No automatic incident response is configured by this script."
