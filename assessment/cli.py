"""Read a private assessment input and emit JSON or static HTML."""
import argparse
import json
from pathlib import Path

from assessment.benchmark import compare, project_roi
from assessment.security import assess
from assessment.report import render

MAX_INPUT = 2 * 1024 * 1024


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def build(data, annual_trials=None, investment_cents=None):
    if not isinstance(data, dict) or set(data) != {"trials", "security"}:
        raise ValueError("invalid_assessment_document")
    if (annual_trials is None) != (investment_cents is None):
        raise ValueError("both_projection_assumptions_required")
    report = compare(data["trials"])
    return {"benchmark": report, "security": assess(data["security"], report["classification"]),
            "projection": project_roi(report, annual_trials, investment_cents)
            if annual_trials is not None else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--format", choices=("json", "html"), default="json")
    parser.add_argument("--annual-trials", type=int)
    parser.add_argument("--investment-cents", type=int)
    args = parser.parse_args()
    try:
        with args.input.open("rb") as stream:
            raw = stream.read(MAX_INPUT + 1)
        if len(raw) > MAX_INPUT:
            raise ValueError("input_too_large")
        data = json.loads(raw, object_pairs_hook=no_duplicates)
        result = build(data, args.annual_trials, args.investment_cents)
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"Rejected: {exc}\n")
    print(render(result) if args.format == "html" else json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
