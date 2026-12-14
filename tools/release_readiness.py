"""Check reviewed release evidence for one exact commit; never publish a release."""
import argparse
import json
from pathlib import Path
import re

GATES = {
    "local-unit-suite": "Complete Python test suite",
    "local-contoso": "Container build and fault/recovery smoke",
    "local-mcp": "Authenticated MCP protocol and negative tests",
    "local-chaos": "Repeated synthetic reliability experiments",
    "local-assessment": "Synthetic benchmark and report generation",
    "bicep-compile": "Static monitoring template compilation",
    "azure-deployment": "Approved sandbox deployment and actual telemetry",
    "azure-agent-diagnosis": "Evidence-based native agent investigation",
    "azure-identity": "Effective permissions and negative access tests",
    "azure-recovery": "Independent recovery measurements",
    "external-provider": "At least one real scoped external read integration",
    "security-review": "Independent review of actual integration controls",
    "comparative-trials": "Reviewed matched trials and actual costs",
    "cleanup": "Resource deletion, revocation and billing review",
}
LOCAL = tuple(GATES)[:6]
FIELDS = {"gate", "status", "commit", "reviewer", "evidence_ref", "classification"}
COMMIT = re.compile(r"[0-9a-f]{40}")
KEY = re.compile(r"[a-z0-9][a-z0-9._-]{0,95}")


def valid_key(value):
    return isinstance(value, str) and KEY.fullmatch(value) is not None


def reject_duplicate_keys(pairs):
    """Reject ambiguous JSON evidence before it becomes a dictionary."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def evaluate(manifest):
    if not isinstance(manifest, dict) or set(manifest) != {"commit", "records"}:
        raise ValueError("invalid_manifest")
    commit, records = manifest["commit"], manifest["records"]
    if not isinstance(commit, str) or COMMIT.fullmatch(commit) is None:
        raise ValueError("invalid_commit")
    if not isinstance(records, list) or len(records) > len(GATES):
        raise ValueError("invalid_record_list")
    reviewed = {}
    for row in records:
        if not isinstance(row, dict) or set(row) != FIELDS:
            raise ValueError("invalid_record")
        gate = row["gate"]
        if not isinstance(gate, str) or gate not in GATES or gate in reviewed:
            raise ValueError("unknown_or_duplicate_gate")
        if row["commit"] != commit or row["status"] not in ("pass", "fail"):
            raise ValueError("mismatched_commit_or_status")
        expected = "local-ci" if gate in LOCAL else "live-observed"
        if row["classification"] != expected:
            raise ValueError("wrong_evidence_classification")
        if not valid_key(row["reviewer"]) or not valid_key(row["evidence_ref"]):
            raise ValueError("reviewer_and_evidence_required")
        reviewed[gate] = row
    gates = {gate: reviewed[gate]["status"] if gate in reviewed else "unverified"
             for gate in GATES}
    return {
        "commit": commit, "gates": gates,
        "local_candidate_ready": all(gates[g] == "pass" for g in LOCAL),
        "stable_review_eligible": all(s == "pass" for s in gates.values()),
        "failed": [g for g, s in gates.items() if s == "fail"],
        "unverified": [g for g, s in gates.items() if s == "unverified"],
        "limitations": "Checks supplied records only; cannot authenticate reviewers, evidence or actual gate results. No release authorization or certification.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--require", choices=("candidate", "stable"))
    args = parser.parse_args()
    try:
        with args.manifest.open("rb") as stream:
            raw = stream.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            raise ValueError("manifest_too_large")
        result = evaluate(json.loads(raw, object_pairs_hook=reject_duplicate_keys))
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"Rejected: {exc}\n")
    print(json.dumps(result, indent=2))
    if args.require == "candidate" and not result["local_candidate_ready"]:
        raise SystemExit(1)
    if args.require == "stable" and not result["stable_review_eligible"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
