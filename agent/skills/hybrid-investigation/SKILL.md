---
name: hybrid-investigation
description: Correlate approved read-only observations from the synthetic hybrid inventory without inferring causation.
---

# Hybrid investigation

Review the inventory and the approved scope before investigating a cross-environment incident. Use the supplied UTC reference time, distinguish available, unavailable, unknown and stale observations, and report provider, scope and resource identity for every finding.

Compare degraded dependencies against the observed service graph. Correlation is a candidate for further investigation, not proof of cause. If any observation is missing or stale, mark the investigation incomplete. Never substitute fixture values for live monitoring.

Return an evidence summary, candidate dependencies, missing signals, alternative explanations and a human-reviewed next step. Do not execute actions, change permissions, request credentials or expand resource scope.

## Boundary

The v0.7 federation runs locally; this skill is a reference procedure, not an installed Azure connector or native tool assignment. All current observations are synthetic.
