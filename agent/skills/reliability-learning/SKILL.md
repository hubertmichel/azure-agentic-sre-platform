---
name: reliability-learning
description: Turn reviewed incident evidence and synthetic reliability tests into draft prevention work without automatic execution.
---

# Reliability learning

Review the incident classification, the expected scenario outcome, baseline evidence, fault observations, recovery checks and cleanup. An experiment may pass because it correctly rejects a persistent or flapping recovery. Never equate a passed experiment with a recovered service.

Separate the failure mechanism from the human intervention mechanism. Identify recurring, reviewed intervention signatures by service, action, category and owner. Keep synthetic examples separate from observed human activity. Propose a prevention change, regression scenario, expected evidence and accountable owner.

Do not execute experiments on a live environment, approve actions, write knowledge or create tickets. Never infer measured human interventions or agent performance from the synthetic runner.

## Boundary

The v0.8 suite is a local deterministic lab, not a native Azure chaos connector or model evaluation. All improvement candidates require human review and independent evidence.
