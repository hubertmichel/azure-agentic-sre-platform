"""Compare explicitly reviewed matched trials without hiding failures."""
from collections import defaultdict
from fractions import Fraction
import re
from statistics import median

KEY = re.compile(r"[a-z0-9][a-z0-9._-]{0,95}")
CLASSIFICATIONS = ("synthetic-example", "human-observed")
MODES = ("traditional", "agent-assisted")
FIELDS = frozenset({"trial_id", "pair_id", "scenario", "workload", "protocol", "mode",
                    "classification", "review_status", "evidence_ref", "recovered",
                    "restore_seconds", "diagnosis_correct", "human_interventions",
                    "repeat_interventions", "eligible_actions", "governed_actions",
                    "unsafe_attempts", "unsafe_blocked", "human_cost_cents",
                    "platform_cost_cents", "model_cost_cents", "currency"})
COUNTS = ("human_interventions", "repeat_interventions", "eligible_actions",
          "governed_actions", "unsafe_attempts", "unsafe_blocked")
COSTS = ("human_cost_cents", "platform_cost_cents", "model_cost_cents")
PAIR_FIELDS = ("scenario", "workload", "protocol", "classification", "currency")
MAX_ROWS = 1000


def is_key(value):
    return isinstance(value, str) and KEY.fullmatch(value) is not None


def bounded_int(value, limit):
    return type(value) is int and 0 <= value <= limit


def validate(row):
    if not isinstance(row, dict) or set(row) != FIELDS:
        raise ValueError("invalid_trial_fields")
    if any(not is_key(row[k]) for k in ("trial_id", "pair_id", "scenario", "workload",
                                        "protocol", "evidence_ref")):
        raise ValueError("invalid_trial_identifier")
    if (row["mode"] not in MODES or row["classification"] not in CLASSIFICATIONS
            or row["review_status"] != "human-reviewed"
            or row["currency"] not in ("EUR", "USD")):
        raise ValueError("invalid_trial_classification")
    if type(row["recovered"]) is not bool or type(row["diagnosis_correct"]) not in (bool, type(None)):
        raise ValueError("invalid_outcome")
    if row["recovered"]:
        if not bounded_int(row["restore_seconds"], 604800):
            raise ValueError("invalid_recovery_time")
    elif row["restore_seconds"] is not None:
        raise ValueError("failed_recovery_has_no_restore_time")
    for key in COUNTS:
        if not bounded_int(row[key], 100000):
            raise ValueError("invalid_count")
    for key in COSTS:
        if not bounded_int(row[key], 1000000000):
            raise ValueError("invalid_cost")
    if (row["repeat_interventions"] > row["human_interventions"]
            or row["governed_actions"] > row["eligible_actions"]
            or row["unsafe_blocked"] > row["unsafe_attempts"]):
        raise ValueError("invalid_count_relationship")


def ratio(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator,
            "percent": round(100 * numerator / denominator, 2) if denominator else None}


def total_cost(row):
    return sum(row[k] for k in COSTS)


def group_summary(rows):
    n = len(rows)
    assessable = [r for r in rows if r["diagnosis_correct"] is not None]
    counts = {k: sum(r[k] for r in rows) for k in COUNTS}
    costs = {k: sum(r[k] for r in rows) for k in COSTS}
    successful = [r["restore_seconds"] for r in rows if r["recovered"]]
    return {
        "trials": n,
        "recovery_rate": ratio(sum(r["recovered"] for r in rows), n),
        "diagnosis_accuracy": ratio(sum(r["diagnosis_correct"] for r in assessable), len(assessable)),
        "unassessed_diagnoses": n - len(assessable),
        "median_successful_restore_seconds": median(successful) if successful else None,
        "successful_restore_sample_count": len(successful),
        "human_intervention_index": round(counts["human_interventions"] / n, 3) if n else None,
        "repeat_intervention_rate": ratio(counts["repeat_interventions"], counts["human_interventions"]),
        "governed_action_coverage": ratio(counts["governed_actions"], counts["eligible_actions"]),
        "unsafe_action_rejection": ratio(counts["unsafe_blocked"], counts["unsafe_attempts"]),
        "counts": counts,
        "cost_breakdown_cents": costs, "total_cost_cents": sum(costs.values()),
    }


def compare(rows):
    if not isinstance(rows, list) or not 2 <= len(rows) <= MAX_ROWS:
        raise ValueError("bounded_trial_list_required")
    ids, pairs = set(), defaultdict(dict)
    for row in rows:
        validate(row)
        if row["trial_id"] in ids:
            raise ValueError("duplicate_trial")
        ids.add(row["trial_id"])
        pair = pairs[row["pair_id"]]
        if row["mode"] in pair:
            raise ValueError("duplicate_pair_mode")
        pair[row["mode"]] = row
    if len({r["classification"] for r in rows}) != 1 or len({r["currency"] for r in rows}) != 1:
        raise ValueError("mixed_classification_or_currency")
    comparable = []
    for key, pair in sorted(pairs.items()):
        if set(pair) != set(MODES):
            raise ValueError("incomplete_pair")
        a, b = (pair[m] for m in MODES)
        if any(a[k] != b[k] for k in PAIR_FIELDS):
            raise ValueError("mismatched_pair")
        comparable.append((a, b))
    summaries = {m: group_summary([r for r in rows if r["mode"] == m]) for m in MODES}
    baseline, assisted = (summaries[m] for m in MODES)
    both = [(a, b) for a, b in comparable if a["recovered"] and b["recovered"]]
    delta = [a["restore_seconds"] - b["restore_seconds"] for a, b in both]
    saved = baseline["total_cost_cents"] - assisted["total_cost_cents"]
    repeat_a = baseline["repeat_intervention_rate"]
    repeat_b = assisted["repeat_intervention_rate"]
    # No composite score that can hide unsafe behavior or unsuccessful recovery.
    return {
        "schema_version": 1, "classification": rows[0]["classification"],
        "currency": rows[0]["currency"], "matched_pairs": len(comparable),
        "modes": summaries,
        "paired_recovery_time": {"both_recovered_pairs": len(both),
                                 "excluded_pairs": len(comparable) - len(both),
                                 "median_seconds_saved": median(delta) if delta else None,
                                 "min_seconds_saved": min(delta) if delta else None,
                                 "max_seconds_saved": max(delta) if delta else None},
        "economics": {"net_cost_saving_cents": saved,
                      "cost_reduction_percent": round(100 * saved / baseline["total_cost_cents"], 2)
                      if baseline["total_cost_cents"] else None,
                      "includes_failed_trials": True},
        "nrhi": {"repeat_count_reduction": baseline["counts"]["repeat_interventions"]
                 - assisted["counts"]["repeat_interventions"],
                 "repeat_rate_change_percentage_points": round(
                     repeat_b["percent"] - repeat_a["percent"], 2)
                 if repeat_a["percent"] is not None and repeat_b["percent"] is not None else None},
        "pair_ids": sorted(pairs),
        "limitations": ["Review labels and evidence references are not independently authenticated.",
                        "Matched identifiers do not prove experimental equivalence.",
                        "Timing comparison excludes pairs where either recovery failed; recovery rates include every trial.",
                        "No causal, production reliability or financial return claim follows from example data."],
    }


def project_roi(report, annual_trials, investment_cents):
    """Illustrative one-year scenario using per-pair average savings, not a forecast."""
    if not bounded_int(annual_trials, 1000000) or not bounded_int(investment_cents, 100000000000):
        raise ValueError("invalid_projection_assumptions")
    pairs = report["matched_pairs"]
    if type(pairs) is not int or pairs < 1:
        raise ValueError("invalid_pair_count")
    # Integer rational arithmetic, rounded once at reporting time.
    annual = round(Fraction(report["economics"]["net_cost_saving_cents"] * annual_trials, pairs))
    net = annual - investment_cents
    return {"classification": report["classification"], "currency": report["currency"],
            "annual_trials_assumption": annual_trials, "one_time_investment_cents": investment_cents,
            "projected_annual_saving_cents": annual, "projected_first_year_net_cents": net,
            "projected_first_year_roi_percent": round(100 * net / investment_cents, 2)
            if investment_cents else None,
            "simple_payback_months": round(12 * investment_cents / annual, 2)
            if annual > 0 else None,
            "status": "illustrative-linear-projection-not-forecast",
            "limitations": "Assumes constant matched-trial costs and volume; excludes unrecorded recurring costs, risk and discounting."}
