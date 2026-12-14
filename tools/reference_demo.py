"""Generate one reproducible offline reference demonstration.

Components are run in sequence, not a live agent orchestration. The output
contains synthetic observations and fictional assessment inputs only.
"""
import argparse
import json
from pathlib import Path

from assessment.cli import build
from hybrid.federation import Federation, FixtureAdapter, SCOPES
from reliability.chaos import run_suite
from reliability.nrhi import summarize
from tools.check_handoff import validate_catalog

ROOT = Path(__file__).resolve().parents[1]


def run(repeat=1):
    catalog_ok = validate_catalog()
    federation = Federation({p: FixtureAdapter(p) for p in SCOPES})
    correlation = federation.correlate("2026-01-01T10:15:00Z")
    chaos = run_suite(repeat, allow_local_faults=True)
    records = json.loads((ROOT / "reliability/examples/interventions.json").read_text())
    nrhi = summarize(records)
    assessment = build(json.loads((ROOT / "assessment/examples/assessment.json").read_text()))
    return {
        "classification": "synthetic-reference-demo",
        "catalog_valid": catalog_ok,
        "hybrid_correlation": correlation,
        "chaos": chaos,
        "nrhi_example": nrhi,
        "assessment_example": assessment,
        "passed": catalog_ok and correlation["status"] == "available"
                  and chaos["passed_count"] == chaos["trial_count"],
        "live_agent_evaluation": "not_run",
        "limitations": "Independent local demonstrations, not integrated Azure orchestration or measured economic results.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeat", type=int, default=1)
    args = parser.parse_args()
    try:
        report = run(args.repeat)
    except ValueError as exc:
        parser.exit(2, f"Rejected: {exc}\n")
    print(json.dumps(report, indent=2, allow_nan=False))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
