"""Local CLI. Each invocation needs only its own role's token."""
import argparse
import json
import os
import time
import urllib.error
import urllib.request
import uuid

BASE = "http://127.0.0.1:8766"


def request(role, path, body=None):
    token = os.environ.get(f"CONTOSO_{role.upper()}_TOKEN")
    if not token:
        raise SystemExit(f"Missing token for {role}")
    headers = {"Authorization": f"Bearer {token}"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body, allow_nan=False).encode()
    req = urllib.request.Request(BASE + path, data=data, headers=headers)
    # Never send the lab credential through an environment-configured proxy.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=10) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise SystemExit(f"Rejected ({error.code}): {error.read().decode()}") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("propose")
    p.add_argument("--generation", type=int, required=True)
    p.add_argument("--id", default=None, help="Reuse an ID for an identical retry")
    for command in ("approve", "execute"):
        p = sub.add_parser(command)
        p.add_argument("id")
        p.add_argument("digest")
    p = sub.add_parser("verify")
    p.add_argument("id")
    p = sub.add_parser("status")
    p.add_argument("id")
    sub.add_parser("audit")
    sub.add_parser("state")
    sub.add_parser("probe")
    args = parser.parse_args()
    if args.command == "propose":
        result = request("proposer", "/propose", {
            "id": args.id or str(uuid.uuid4()), "target": "orders-api-sim",
            "operation": "restore_baseline", "expected_generation": args.generation})
    elif args.command in ("approve", "execute"):
        role = {"approve": "approver", "execute": "executor"}[args.command]
        result = request(role, "/" + args.command, {"id": args.id, "digest": args.digest})
    elif args.command == "verify":
        action = request("verifier", "/actions/" + args.id)
        if action["status"] != "executed":
            raise SystemExit("Action is not awaiting verification")
        generation = action["execution_generation"]
        samples = []
        for _ in range(3):
            start = time.monotonic()
            probe = request("verifier", "/probe")
            duration = (time.monotonic() - start) * 1000
            if probe["generation"] != generation:
                raise SystemExit("Probe generation changed; escalate")
            samples.append(round(duration, 3))
        result = request("verifier", "/verify", {
            "id": args.id, "generation": generation, "samples_ms": samples})
    elif args.command == "probe":
        start = time.monotonic()
        result = request("verifier", "/probe")
        result["observed_ms"] = round((time.monotonic() - start) * 1000, 3)
    elif args.command == "status":
        result = request("approver", "/actions/" + args.id)
    elif args.command == "audit":
        result = request("approver", "/audit")
    else:
        result = request("proposer", "/state")
    print(json.dumps(result, indent=2))
    if result and isinstance(result, dict) and result.get("status") == "verification_failed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
