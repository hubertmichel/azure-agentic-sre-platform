# Azure acceptance plan — not yet executed

## Objective

Validate a read-only native Azure SRE Agent investigation of actual exported Contoso telemetry, then independently verify recovery and cleanup. This is a minimum live acceptance trial, not the complete stable-release gate. The v0.6 execution gateway, hybrid HTTP simulator and v0.8 fault harness are separate local labs; connecting them to a live agent or giving cloud write authority is outside this plan.

## Approval record (before provisioning)

Document the exact sandbox subscription, two dedicated resource groups, region and model availability, operator and approver, maximum approved duration, estimated resource/model/telemetry cost, spending threshold and cleanup owner. Verify current pricing and product prerequisites using the official documentation linked from the [investigation lab](agent-investigation-lab.md). Budget alerts are not hard spending caps. Do not proceed when any of these is unknown or unapproved. No cloud provisioning is initiated by this repository's CI.

## Ordered acceptance steps

| Gate | Procedure | Evidence required |
|---|---|---|
| 1 — Monitoring | Review the Bicep what-if and deploy only the monitoring foundation using the [deployment guide](deployment.md). | Reviewed plan, successful deployment and exact inventory |
| 2 — Actual application telemetry | Run the [Contoso lab](contoso-lab.md) with approved telemetry export; capture non-overlapping baseline and degraded windows. | Actual ingestion, UTC windows, image/commit/version, request count, p95 and errors |
| 3 — Native agent | Follow [agent investigation](agent-investigation-lab.md). Inspect the preview CLI or use the supported portal path. | Agent version/configuration, actual resource selection, provisioning and tool settings |
| 4 — Effective identity | Verify both agent identities and the separate chat operator, inherited roles and connected tools. Disable unexpected automatic plans. | Exact read scope, no elevated or write access, actual negative read/authorization tests |
| 5 — Investigation | Ask the agent to investigate the observed degradation with explicit time bounds; compare with independent KQL and release evidence. | Tool-call record, supported hypotheses, contradictions, human-reviewed diagnosis |
| 6 — Recovery | Human restores the nominal local application configuration; generate fresh traffic. | Actual independently measured recovery, sufficient observations and agreed sustained SLO |
| 7 — Cleanup | Stop local workloads; revoke connector access and exact lab grants, inspect dedicated groups and delete only approved disposable resources. | Deletion confirmed, external grants revoked, billing checked |

Stop immediately if scope is wrong, a write or escalation is requested, telemetry is missing, the time or spending threshold is reached, or the owner cannot verify cleanup. On partial failure inspect the actual resources before retrying. Do not mark missing evidence as a pass.

## Record and review evidence

Use the existing [trial evidence template](../evidence/trial.example.json) and its validator. Capture actual role assignments, source revision, query results, redacted tool transcripts, independent recovery observations, timestamps and any failed steps. Raw evidence must stay outside the public repository. Have a separate reviewer inspect the originals and the negative tests.

The [release-readiness manifest](../evidence/release-readiness.example.json) may reference only reviewed evidence for the exact release commit. Do not fill the live gates using synthetic fixtures or copy a pass from another commit.

## Remaining stable-release requirements

A separate explicitly scoped real external-provider read integration, independent security review, matched traditional/agent-assisted trials and actual costs are also required. Native agent evaluation of specialization and any external execution adapter must be validated before claims about them. A successful minimum read-only trial does not justify autonomous cloud writes or production readiness.
