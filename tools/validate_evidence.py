"""Check a private lab summary; does not authenticate its contents."""
import argparse
import json
import math
from pathlib import Path


def validate(data):
    errors = []
    if not isinstance(data, dict):
        return ["summary must be an object"]
    trial_id = data.get("trial_id")
    if not isinstance(trial_id, str) or not trial_id.strip() or trial_id.startswith("example-"):
        errors.append("real trial_id required")
    phases = data.get("phases")
    if not isinstance(phases, dict):
        return errors + ["phases object required"]
    for phase in ("baseline", "degraded", "recovered"):
        row = phases.get(phase)
        if not isinstance(row, dict):
            errors.append(f"{phase}: measurements required")
            continue
        count = row.get("requests")
        if type(count) is not int or count < 10:
            errors.append(f"{phase}: at least 10 requests required")
        p95 = row.get("p95_ms")
        if type(p95) not in (int, float) or not math.isfinite(p95) or p95 < 0:
            errors.append(f"{phase}: valid p95 required")
        elif phase == "degraded" and not 2500 < p95 < 6000:
            errors.append("degraded: expected 2500 < p95 < 6000 ms")
        elif phase != "degraded" and not p95 < 500:
            errors.append(f"{phase}: expected p95 < 500 ms")
        failure = row.get("failure_pct")
        if type(failure) not in (int, float) or not math.isfinite(failure) or not 0 <= failure <= 100:
            errors.append(f"{phase}: valid failure percentage required")
        elif phase != "degraded" and failure >= 1:
            errors.append(f"{phase}: expected failure rate < 1%")
    for gate in ("read_only_confirmed", "diagnosis_validated", "negative_test_passed"):
        if data.get(gate) is not True:
            errors.append(f"{gate}: independent confirmation required")
    refs = data.get("evidence_references")
    if not isinstance(refs, list) or not refs or not all(isinstance(x, str) and x.strip() for x in refs):
        errors.append("nonempty evidence references required")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    args = parser.parse_args()
    try:
        errors = validate(json.loads(args.summary.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Cannot read summary: {exc}\n")
    for error in errors:
        print(error)
    if errors:
        print("NOT ACCEPTED: incomplete or failed gates")
        return 1
    print("Structurally accepted; independent evidence review still required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
