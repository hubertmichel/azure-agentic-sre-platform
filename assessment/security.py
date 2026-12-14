"""Review a finite control checklist; never certify a deployment."""
from assessment.benchmark import CLASSIFICATIONS, is_key

CONTROLS = {
    "scope-isolation": "Exact provider, tenant and resource scope",
    "role-separation": "Independent proposal, approval, execution and verification roles",
    "default-off": "Explicit enablement for mutation",
    "approval-binding": "Exact action, parameters, expiry and policy binding",
    "replay-protection": "Idempotency and concurrent execution fencing",
    "input-validation": "Malformed inputs rejected without fallback",
    "credential-handling": "Scoped credentials and no secret leakage",
    "network-boundary": "Approved transport, endpoint and egress controls",
    "independent-verification": "Fresh evidence and refusal of false recovery",
    "audit-and-revocation": "Traceable decisions and credential revocation",
    "prompt-injection": "Untrusted tool content cannot expand authority",
    "live-provider-isolation": "Actual cloud identities and negative access tests",
}
FIELDS = {"control_id", "status", "classification", "review_status", "evidence_ref"}


def assess(records, classification):
    if classification not in CLASSIFICATIONS or not isinstance(records, list) or len(records) > len(CONTROLS):
        raise ValueError("invalid_security_input")
    reviewed = {}
    for row in records:
        if not isinstance(row, dict) or set(row) != FIELDS:
            raise ValueError("invalid_control_fields")
        key = row["control_id"]
        if not isinstance(key, str) or key not in CONTROLS or key in reviewed:
            raise ValueError("unknown_or_duplicate_control")
        if (row["classification"] != classification or row["review_status"] != "human-reviewed"
                or row["status"] not in ("pass", "fail", "unverified")):
            raise ValueError("invalid_control_review")
        if row["status"] in ("pass", "fail") and not is_key(row["evidence_ref"]):
            raise ValueError("evidence_required")
        if row["status"] == "unverified" and row["evidence_ref"] is not None:
            raise ValueError("unverified_evidence_must_be_null")
        reviewed[key] = row
    controls = [{"control_id": k, "description": desc,
                 "status": reviewed[k]["status"] if k in reviewed else "unverified",
                 "evidence_ref": reviewed[k]["evidence_ref"] if k in reviewed else None}
                for k, desc in CONTROLS.items()]
    counts = {s: sum(c["status"] == s for c in controls) for s in ("pass", "fail", "unverified")}
    return {"classification": classification, "controls": controls, "counts": counts,
            "status": "blocked" if counts["fail"] else "incomplete" if counts["unverified"] else "all-reported-pass",
            "certification": False,
            "limitations": "This checklist summarizes supplied review labels, not independently verified control operation or compliance."}
