"""Query the lab federation without granting an agent provider credentials."""
import argparse
import json
import os

from hybrid.federation import Federation, FixtureAdapter, LoopbackAdapter, SCOPES
from hybrid.provider import PORT, PROVIDERS


def build_federation(http=False, port=PORT):
    adapters = {p: FixtureAdapter(p) for p in SCOPES}
    if http:
        for p in PROVIDERS:
            adapters[p] = LoopbackAdapter(p, port, os.environ.get(f"CONTOSO_{p.upper()}_READ_TOKEN", ""))
    return Federation(adapters)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--http", action="store_true", help="Use the local provider API for AWS/on-prem")
    parser.add_argument("--port", type=int, default=PORT)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("inventory")
    p = sub.add_parser("read")
    p.add_argument("provider")
    p.add_argument("scope")
    p.add_argument("resource_id")
    p = sub.add_parser("correlate")
    p.add_argument("--at", required=True)
    args = parser.parse_args()
    try:
        fed = build_federation(args.http, args.port)
        if args.command == "inventory":
            result = fed.inventory()
        elif args.command == "read":
            result = fed.read(args.provider, args.scope, args.resource_id)
        else:
            result = fed.correlate(args.at)
    except ValueError as exc:
        parser.exit(2, f"Rejected: {exc}\n")
    print(json.dumps(result, indent=2))
    if (isinstance(result, dict) and result.get("status") in ("incomplete", "unavailable")
            or isinstance(result, list) and any(x["status"] != "available" for x in result)):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
