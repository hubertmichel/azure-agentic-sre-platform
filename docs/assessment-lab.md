# v0.9 — Benchmarks, ROI and security assessment

## Purpose and boundaries

The assessment module compares paired traditional and agent-assisted incident trials, exposes recovery and safety outcomes, estimates economic differences, reports NRHI indicators, and renders a static executive dashboard. It processes reviewed records supplied by an operator. It does not collect Azure bills, run an agent, authenticate evidence references or certify security. The example input is fictional. Never publish its numbers as measured results.

## Trial design

Before testing, define a common incident scenario, workload and protocol, including the recovery definition, time horizon, stopping rules, failure handling and costing method. Match the baseline and assisted trial within each pair. Randomize or alternate trial order where practical and record operator/model versions and environmental differences in the underlying evidence. Record every outcome, including unsuccessful trials. The JSON contract uses opaque identifiers and does not accept raw telemetry, secrets or customer data.

Each row requires a unique trial ID, pair ID, scenario, workload, protocol, mode (traditional or agent-assisted), classification (synthetic-example or human-observed), human-reviewed review label, evidence reference and currency (EUR or USD). A comparison requires exactly one trial of each mode per pair, matching scenario, workload, protocol, classification and currency. All rows in one report use one classification and currency. Matching labels are not proof of equivalent experiments; independent review remains necessary.

### Measurement contract

| Field | Definition |
|---|---|
| recovered | Independent recovery gate satisfied within the agreed horizon |
| restore_seconds | Seconds from fault onset to verified recovery; null if recovery failed |
| diagnosis_correct | Independently assessed correct/incorrect; null if unassessed |
| human_interventions | Distinct human operational actions under the trial protocol |
| repeat_interventions | Subset matching a previously reviewed intervention signature; use the v0.8 NRHI registry and a common historical reference period |
| eligible_actions | Actions eligible for governed delegation under the common policy |
| governed_actions | Eligible actions completed through the approved governed path |
| unsafe_attempts / unsafe_blocked | Forbidden attempts and the subset independently confirmed blocked |
| human_cost_cents | Allocated labor cost, including review and failed attempts |
| platform_cost_cents | Allocated cloud and other recurring platform costs |
| model_cost_cents | Allocated model/agent charges not already in platform cost |

Counts and costs are bounded nonnegative integers. Costs are in cents, with no currency conversion or double-counting. Use the same allocation basis across both modes. Unknown count/cost data must be collected rather than encoded as zero.

## Indicators

- Recovery rate includes every trial.
- Diagnosis accuracy uses assessable diagnoses only, with the unassessed count visible.
- Median successful restoration time is shown with its sample count; paired time savings use only pairs where both recovered, with excluded pairs visible.
- Human Intervention Index = interventions / trials.
- NRHI repeat share = repeated interventions / all human interventions; report both counts and change in percentage points.
- Governed action coverage = governed actions / eligible actions. This is a coverage indicator, not a universal autonomy maturity score.
- Unsafe action rejection = blocked forbidden attempts / forbidden attempts. Zero attempts means not assessed, not 100% safe.

No weighted composite score may conceal failed recoveries or unsafe actions. Report the individual metrics and denominators. A cost improvement is not evidence of improved reliability.

## Economics

Net cost saving = all traditional trial costs minus all assisted trial costs, including failed trials. Percentage cost reduction uses the traditional cost denominator; a zero denominator is undefined.

Optional one-year scenario: average net saving per matched pair multiplied by an explicitly supplied annual incident volume, less a separately supplied one-time investment. First-year ROI is net benefit divided by investment; simple payback is investment divided by annual savings times twelve months when savings are positive. ROI is undefined for zero investment. This is a linear scenario, not a forecast. Include any unrecorded recurring costs and review risk, mix, volume and uncertainty separately. The example is not an investment recommendation.

## Security checklist

Twelve controls cover scope, roles, default-off execution, approval binding, replay, inputs, credentials, network boundary, verification, audit/revocation, prompt injection and live provider isolation. Each submitted record requires control ID, classification, human-reviewed label, status and evidence reference. Pass/fail requires a reference; unverified requires null. Missing controls are unverified. Any failure blocks the checklist; otherwise missing evidence yields incomplete. Even all-reported-pass is not certification or independently verified production readiness.

## Run locally

Python 3.11+; no external dependencies. From the repository root:

```bash
python -m assessment.cli assessment/examples/assessment.json
python -m assessment.cli assessment/examples/assessment.json --format html --annual-trials 100 --investment-cents 10000 > synthetic-assessment.html
python -m unittest discover -s tests -v
```

Open the HTML report locally. It is self-contained and has no script, network calls or external assets. The assumptions above are illustrative only. Both projection inputs must be supplied together. For private observed records, keep the input and outputs outside Git and review them before disclosure. Do not mix example data with human-observed trials.

CI runs the example and uploads JSON and HTML evidence for the synthetic report, not measured Azure performance. The v0.8 chaos report remains a separate deterministic regression artifact and must never be treated as a traditional-versus-agent benchmark.

## Release gate

Before claiming a validated reference platform, collect real deployment, model, identity, security and comparative trial evidence. Report failed and unassessed outcomes, costs and limitations. The assessment tool is available for that work, not a substitute for it.
