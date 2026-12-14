---
name: governed-remediation
description: Draft a narrowly scoped remediation proposal for the synthetic v0.6 control plane.
---

# Governed remediation

Identify the approved synthetic service and current generation. Present the evidence, exact proposed operation, expected impact, recovery criteria and uncertainty. Only the restore_baseline operation on orders-api-sim is supported in the local reference implementation.

The agent may draft a proposal, not approve it, execute it or verify its own success. An operator must independently review the canonical payload and digest using the approval identity. An independently authorized executor performs the change; the verifier collects fresh observations. Stop on unclear scope, missing evidence, rejection, expiry or failed verification. Never seek other role credentials or bypass a denied operation.

## Boundary

This skill is documentation, not a native connector or permission grant. No write-capable Azure tool or MCP endpoint is configured. The existing enterprise MCP server remains read-only.
