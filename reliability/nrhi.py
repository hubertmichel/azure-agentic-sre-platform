"""Summarize explicitly reviewed human intervention records.

The registry is a pure report over supplied records, not an automatic ticket,
a verified evidence store, or a mechanism for authorizing remediation.
"""
from collections import defaultdict
import re

CATEGORIES = frozenset({"missing_signal", "missing_knowledge", "missing_automation",
                        "design_defect", "legitimate_exception"})
FIELDS = frozenset({"intervention_id", "incident_id", "service_id", "action_key",
                    "category", "owner", "classification", "review_status",
                    "evidence_ref"})
KEY = re.compile(r"[a-z0-9][a-z0-9._-]{0,95}")
MAX_RECORDS = 1000


def summarize(records):
    if not isinstance(records, list) or len(records) > MAX_RECORDS:
        raise ValueError("expected_bounded_record_list")
    unique = {}
    groups = defaultdict(list)
    for record in records:
        if not isinstance(record, dict) or set(record) != FIELDS:
            raise ValueError("invalid_record_fields")
        if any(not isinstance(record[k], str) or KEY.fullmatch(record[k]) is None
               for k in FIELDS):
            raise ValueError("invalid_record_value")
        if (record["review_status"] != "human-reviewed"
                or record["classification"] not in ("synthetic-example", "human-observed")
                or record["category"] not in CATEGORIES):
            raise ValueError("unreviewed_or_unknown_record")
        identifier = record["intervention_id"]
        if identifier in unique:
            if unique[identifier] != record:
                raise ValueError("conflicting_intervention_id")
            continue
        unique[identifier] = dict(record)
        key = tuple(record[k] for k in ("classification", "service_id", "action_key", "category", "owner"))
        groups[key].append(record)
    candidates = []
    summaries = []
    for key, items in sorted(groups.items()):
        classification, service, action, category, owner = key
        incidents = sorted({item["incident_id"] for item in items})
        summary = {
            "classification": classification, "service_id": service, "action_key": action,
            "category": category, "owner": owner, "intervention_count": len(items),
            "distinct_incidents": len(incidents), "repeated_incident_count": max(0, len(incidents)-1),
            "incident_ids": incidents, "evidence_refs": sorted({r["evidence_ref"] for r in items}),
        }
        summaries.append(summary)
        if len(incidents) > 1 and category != "legitimate_exception":
            candidates.append({**summary, "status": "draft-for-human-review",
                "next_step": "review_prevention_and_add_regression_test"})
    return {
        "input_count": len(records), "unique_interventions": len(unique),
        "groups": summaries, "improvement_candidates": candidates,
        "automatic_actions": False,
        "limitations": "Input review labels and evidence references are not independently authenticated.",
    }
