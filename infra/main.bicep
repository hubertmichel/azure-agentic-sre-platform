targetScope = 'resourceGroup'

@description('Azure region for monitoring resources')
param location string = resourceGroup().location

@minLength(3)
@maxLength(20)
param prefix string = 'agentic-sre'

var suffix = uniqueString(resourceGroup().id)
var tags = {
  project: 'azure-agentic-sre-platform'
  environment: 'lab'
}

resource workspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: '${prefix}-law-${suffix}'
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
  }
}

resource insights 'Microsoft.Insights/components@2020-02-02' = {
  name: '${prefix}-appi-${suffix}'
  location: location
  kind: 'web'
  tags: tags
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: workspace.id
  }
}

output workspaceId string = workspace.id
output applicationInsightsId string = insights.id
