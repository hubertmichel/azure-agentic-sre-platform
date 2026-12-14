"""Normalize and correlate read-only observations from independently scoped adapters."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from http.client import HTTPException
import json
import math
from pathlib import Path
import re
import urllib.error
import urllib.request

SCOPES = {"azure": "contoso-azure-lab", "aws": "contoso-aws-lab",
          "kubernetes": "contoso-k8s-lab", "onprem": "contoso-dc-lab"}
IDS = {"azure": "orders-api", "aws": "payment-api",
       "kubernetes": "inventory-api", "onprem": "payment-gateway"}
KEYS = {f"{p}:{rid}" for p, rid in IDS.items()}
FIXTURE = Path(__file__).with_name("fixtures.json")
MAX_BODY = 16384
UTC_PATTERN = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z"


class Denied(ValueError):
    """Fixed scope or input denial."""


class Unavailable(RuntimeError):
    """Upstream failed or supplied invalid data."""


def parse_utc(value):
    if not isinstance(value, str) or re.fullmatch(UTC_PATTERN, value) is None:
        raise ValueError("invalid_utc")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def enforce(provider, scope, resource_id):
    if (not isinstance(provider, str) or provider not in SCOPES
            or scope != SCOPES[provider] or resource_id != IDS[provider]):
        raise Denied("outside_approved_scope")


def fixture_record(provider, scope, resource_id):
    enforce(provider, scope, resource_id)
    rows = json.loads(FIXTURE.read_text(encoding="utf-8"))["resources"]
    return next(row for row in rows if row["provider"] == provider)


def normalize(raw, provider, scope, resource_id):
    enforce(provider, scope, resource_id)
    try:
        if not isinstance(raw, dict):
            raise ValueError()
        if (raw["provider"], raw["scope"], raw["resource_id"]) != (provider, scope, resource_id):
            raise ValueError()
        if raw["status"] not in ("healthy", "degraded", "unknown"):
            raise ValueError()
        parse_utc(raw["observed_at"])
        latency = raw["p95_ms"]
        if type(latency) not in (int, float) or not 0 <= latency <= 300000 or not math.isfinite(latency):
            raise ValueError()
        deps = raw["dependencies"]
        if (not isinstance(deps, list) or len(deps) > 10
                or any(not isinstance(d, str) or d not in KEYS or d == f"{provider}:{resource_id}" for d in deps)
                or len(set(deps)) != len(deps)):
            raise ValueError()
        for key in ("kind", "owner", "signal"):
            if not isinstance(raw[key], str) or re.fullmatch(r"[a-z0-9-]{1,64}|request_latency", raw[key]) is None:
                raise ValueError()
        return {key: raw[key] for key in ("provider", "scope", "resource_id", "kind", "owner",
                                          "dependencies", "status", "observed_at", "p95_ms", "signal")}
    except (KeyError, TypeError, ValueError, OverflowError):
        raise Unavailable("invalid_upstream_record") from None


@dataclass(frozen=True)
class FixtureAdapter:
    provider: str

    def read(self, scope, resource_id):
        return normalize(fixture_record(self.provider, scope, resource_id),
                         self.provider, scope, resource_id)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


@dataclass(frozen=True)
class LoopbackAdapter:
    provider: str
    port: int
    token: str = field(repr=False)

    def __post_init__(self):
        if (self.provider not in ("aws", "onprem") or type(self.port) is not int
                or not 1 <= self.port <= 65535 or not isinstance(self.token, str)
                or re.fullmatch(r"[A-Za-z0-9_-]{32,128}", self.token) is None):
            raise ValueError("invalid_adapter_configuration")

    def read(self, scope, resource_id):
        enforce(self.provider, scope, resource_id)
        # Fixed loopback destination and allowlisted identifiers; no caller URL.
        url = f"http://127.0.0.1:{self.port}/v1/{self.provider}/{scope}/{resource_id}"
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + self.token})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        try:
            with opener.open(req, timeout=2) as response:
                if response.headers.get_content_type() != "application/json":
                    raise ValueError()
                data = response.read(MAX_BODY + 1)
                if len(data) > MAX_BODY:
                    raise ValueError()
                raw = json.loads(data)
            return normalize(raw, self.provider, scope, resource_id)
        except (OSError, ValueError, RecursionError, HTTPException):
            raise Unavailable("upstream_unavailable_or_invalid") from None


class Federation:
    def __init__(self, adapters):
        if set(adapters) != set(SCOPES) or any(a.provider != p for p, a in adapters.items()):
            raise ValueError("explicit_adapter_per_provider_required")
        self.adapters = dict(adapters)

    def read(self, provider, scope, resource_id):
        enforce(provider, scope, resource_id)
        try:
            data = self.adapters[provider].read(scope, resource_id)
            return {"classification": "synthetic", "source": "fixture" if isinstance(
                self.adapters[provider], FixtureAdapter) else "loopback-http",
                    "status": "available", "data": data}
        except Unavailable:
            return {"classification": "synthetic", "status": "unavailable",
                    "provider": provider, "scope": scope, "resource_id": resource_id, "data": None}

    def inventory(self):
        return [self.read(p, SCOPES[p], IDS[p]) for p in SCOPES]

    def correlate(self, at):
        reference = parse_utc(at)
        rows = self.inventory()
        observed = {}
        missing = []
        for provider, result in zip(SCOPES, rows):
            row = result["data"]
            if row is None:
                missing.append(provider)
                continue
            age = reference - parse_utc(row["observed_at"])
            if not timedelta(0) <= age <= timedelta(minutes=10) or row["status"] == "unknown":
                missing.append(provider)
                continue
            observed[f"{provider}:{row['resource_id']}"] = row
        edges = sorted([{"upstream": key, "dependency": dep}
                        for key, row in observed.items() if row["status"] == "degraded"
                        for dep in row["dependencies"]
                        if dep in observed and observed[dep]["status"] == "degraded"],
                       key=lambda e: (e["upstream"], e["dependency"]))
        candidates = sorted({e["dependency"] for e in edges})
        return {"classification": "synthetic", "as_of": at,
                "status": "incomplete" if missing else "available",
                "missing_or_stale_providers": missing,
                "correlated_degraded_dependencies": edges,
                "investigation_candidates": candidates,
                "causality": "not_established",
                "action": "human_review_only",
                "observations": rows}
