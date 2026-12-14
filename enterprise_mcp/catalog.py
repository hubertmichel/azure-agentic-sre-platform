"""Deterministic, bounded read-only adapter for synthetic context."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sys

_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "contoso.json"
_DATA = json.loads(_FIXTURE.read_text(encoding="utf-8"))
SERVICE_ID = "orders-api"
UTC_FORMAT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
TOOLS = frozenset({
    "get_service", "get_configuration", "get_runbooks",
    "get_deployment_history", "get_external_observations",
})


def audit(tool, outcome):
    # Fixed labels only; never log tokens, input strings, or payloads.
    print(json.dumps({"component": "enterprise-mcp", "tool": tool,
                      "outcome": outcome}), file=sys.stderr, flush=True)


def _service(tool, service_id):
    if service_id != SERVICE_ID:
        audit(tool, "denied")
        raise ValueError("Service outside approved laboratory scope")
    return _DATA["services"][SERVICE_ID]


def _result(tool, service_id, data, **extra):
    audit(tool, "read")
    return {"source": "contoso-fixture", "classification": "synthetic",
            "service_id": service_id, "data": data, **extra}


def _window(tool, start, end):
    try:
        if not isinstance(start, str) or not isinstance(end, str):
            raise ValueError()
        if not UTC_FORMAT.fullmatch(start) or not UTC_FORMAT.fullmatch(end):
            raise ValueError()
        a, b = [datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                for s in (start, end)]
        if not timedelta(0) < b - a <= timedelta(hours=24):
            raise ValueError()
        return a, b
    except (ValueError, OverflowError):
        audit(tool, "invalid_window")
        raise ValueError("Use UTC timestamps YYYY-MM-DDTHH:MM:SSZ; window must be >0 and <=24h") from None


def _events(tool, service_id, start, end, key):
    service = _service(tool, service_id)
    a, b = _window(tool, start, end)
    items = [row for row in service[key]
             if a <= datetime.fromisoformat(row["at"].replace("Z", "+00:00")) < b]
    return _result(tool, service_id, items[:50], start=start, end=end,
                   returned=min(len(items), 50), truncated=len(items) > 50,
                   status="available" if items else "no_data")


def get_service(service_id: str) -> dict:
    """Return owner, environment, dependencies and illustrative service objectives."""
    tool = "get_service"
    s = _service(tool, service_id)
    return _result(tool, service_id, {k: s[k] for k in
                   ("name", "environment", "owner", "criticality", "slo", "dependencies")})


def get_configuration(service_id: str) -> dict:
    """Return the reviewed synthetic configuration description, not live CMDB state."""
    tool = "get_configuration"
    return _result(tool, service_id, _service(tool, service_id)["configuration"])


def get_runbooks(service_id: str) -> dict:
    """Return reviewed project runbook references, never arbitrary files."""
    tool = "get_runbooks"
    return _result(tool, service_id, _service(tool, service_id)["runbooks"])


def get_deployment_history(service_id: str, start: str, end: str) -> dict:
    """Return synthetic deployment events within a half-open UTC window of at most 24h."""
    return _events("get_deployment_history", service_id, start, end, "deployments")


def get_external_observations(service_id: str, start: str, end: str) -> dict:
    """Return synthetic external monitoring observations, not live measurements."""
    return _events("get_external_observations", service_id, start, end, "observations")
