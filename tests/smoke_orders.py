"""Black-box test for a locally running Orders API (stdlib only)."""
import argparse
import json
import time
import urllib.request


def request(base, path):
    start = time.monotonic()
    with urllib.request.urlopen(base + path, timeout=10) as response:
        assert response.status == 200
        data = json.load(response)
    return data, time.monotonic() - start


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8080")
    parser.add_argument("--version", required=True)
    parser.add_argument("--delay-ms", type=int, default=0)
    args = parser.parse_args()
    base = args.url.rstrip("/")
    for attempt in range(30):
        try:
            health, _ = request(base, "/healthz")
            break
        except (OSError, ValueError):
            if attempt == 29:
                raise
            time.sleep(1)
    assert health["status"] == "ok" and health["version"] == args.version
    order, duration = request(base, "/orders")
    assert order["version"] == args.version
    assert order["orders"][0]["id"] == "synthetic-001"
    if args.delay_ms:
        assert duration >= args.delay_ms / 1000 * 0.95, duration
    else:
        assert duration < 2, duration
    print(json.dumps({"version": args.version, "observed_seconds": round(duration, 3)}))


if __name__ == "__main__":
    main()
