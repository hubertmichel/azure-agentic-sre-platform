#!/usr/bin/env bash
# Read-only inspection; no cloud writes. Output remains local.
set -euo pipefail
: "${SUBSCRIPTION_ID:?Set the sandbox subscription ID}"
: "${AGENT_RG:?Set the agent resource group}"
: "${AGENT_NAME:?Set the agent name}"
: "${TARGET_RG:?Set the dedicated monitoring resource group}"
[[ "$(az account show --query id -o tsv)" == "$SUBSCRIPTION_ID" ]] || { echo "Select the approved subscription first." >&2; exit 1; }
az sre agent show --resource-group "$AGENT_RG" --name "$AGENT_NAME" --query '{state:properties.provisioningState,model:properties.defaultModel,knowledgeGraph:properties.knowledgeGraphConfiguration,action:properties.actionConfiguration}' -o json
az sre identity show --resource-group "$AGENT_RG" --agent-name "$AGENT_NAME" --query userAssignedIdentities -o json
az sre managed-resource list --resource-group "$AGENT_RG" --agent-name "$AGENT_NAME" -o table
az resource list --resource-group "$TARGET_RG" --query '[].{name:name,type:type}' -o table
echo "Inspect SAMI/UAMI effective roles, inherited grants, user OBO permissions and connector access separately. This output is not an authorization proof."
