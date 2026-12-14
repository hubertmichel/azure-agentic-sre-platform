"""Local-only reliability lab command line."""
import argparse
import json
from pathlib import Path

from reliability.chaos import SCENARIOS, run_suite, run_trial
from reliability.nrhi import summarize

MAX_INPUT = 1024 * 1024


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("catalog")
    trial = sub.add_parser("run")
    trial.add_argument("scenario", choices=SCENARIOS)
    trial.add_argument("--allow-local-faults", action="store_true", required=True)
    suite = sub.add_parser("suite")
    suite.add_argument("--repeat", type=int, default=1)
    suite.add_argument("--allow-local-faults", action="store_true", required=True)
    nrhi = sub.add_parser("nrhi")
    nrhi.add_argument("records", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "catalog":
            result = {name: {"fault": spec.fault, "affected": spec.affected,
                             "expected_recovery_checks": [f is None for f in spec.recovery_faults]}
                      for name, spec in SCENARIOS.items()}
        elif args.command == "run":
            result = run_trial(args.scenario, allow_local_faults=args.allow_local_faults)
        elif args.command == "suite":
            result = run_suite(args.repeat, allow_local_faults=args.allow_local_faults)
        else:
            with args.records.open("rb") as stream:
                raw = stream.read(MAX_INPUT + 1)
            if len(raw) > MAX_INPUT:
                raise ValueError("input_too_large")
            result = summarize(json.loads(raw))
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"Rejected: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False))
    if args.command == "run" and not (result["experiment_passed"] and result["cleanup_complete"]):
        raise SystemExit(1)
    if args.command == "suite" and result["passed_count"] != result["trial_count"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
