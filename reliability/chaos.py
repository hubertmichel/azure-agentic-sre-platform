"""Controlled synthetic faults through the real v0.7 federation.

No cloud API, network fault injection, external target, or live model is used.
Each trial owns its in-memory state; cleanup runs even if observation fails.
"""
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from types import MappingProxyType
import uuid

from hybrid.federation import (
    Federation, FixtureAdapter, SCOPES, IDS, Unavailable, enforce, fixture_record, normalize, parse_utc,
)

REFERENCE = datetime(2026, 1, 1, 10, 15, tzinfo=timezone.utc)
THRESHOLD_MS = 500
PROVIDERS = tuple(SCOPES)


@dataclass(frozen=True)
class Scenario:
    fault: str
    affected: tuple
    missing: tuple
    candidates: tuple
    recovery_faults: tuple = (None, None)


SCENARIOS = MappingProxyType({
    "dependency-latency": Scenario("latency", ("azure", "aws", "onprem"), (),
                                   ("aws:payment-api", "onprem:payment-gateway")),
    "provider-outage": Scenario("outage", ("aws",), ("aws",), ()),
    "stale-telemetry": Scenario("stale", ("onprem",), ("onprem",), ()),
    "malformed-identity": Scenario("malformed", ("aws",), ("aws",), ()),
    "unknown-health": Scenario("unknown", ("kubernetes",), ("kubernetes",), ()),
    "persistent-outage": Scenario("outage", ("aws",), ("aws",), (), ("outage", "outage")),
    "flapping-recovery": Scenario("outage", ("aws",), ("aws",), (), (None, "outage")),
})


def utc(value):
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


class SyntheticLab:
    def __init__(self):
        self.fault = None
        self.affected = ()
        self.at = REFERENCE
        self.rows = {p: deepcopy(fixture_record(p, SCOPES[p], IDS[p])) for p in PROVIDERS}

    def inject(self, fault, affected, at):
        # Only private, fixed lab scenarios may alter this in-memory state.
        if (fault not in (None, "latency", "outage", "stale", "malformed", "unknown")
                or any(p not in PROVIDERS for p in affected)):
            raise ValueError("unsupported_local_fault")
        self.fault, self.affected, self.at = fault, tuple(affected), at

    def clear(self):
        self.fault, self.affected = None, ()

    def read(self, provider, scope, resource_id):
        enforce(provider, scope, resource_id)
        row = deepcopy(self.rows[provider])
        row.update(status="healthy", p95_ms=100, observed_at=utc(self.at))
        if provider in self.affected:
            if self.fault == "outage":
                raise Unavailable("synthetic_provider_outage")
            if self.fault == "latency":
                row.update(status="degraded", p95_ms=3000)
            elif self.fault == "stale":
                row["observed_at"] = utc(self.at - timedelta(minutes=11))
            elif self.fault == "malformed":
                row["scope"] = "synthetic-invalid-scope"
            elif self.fault == "unknown":
                row["status"] = "unknown"
        return normalize(row, provider, scope, resource_id)


@dataclass(frozen=True)
class LabAdapter(FixtureAdapter):
    lab: SyntheticLab

    def read(self, scope, resource_id):
        return self.lab.read(self.provider, scope, resource_id)


def healthy(report):
    """Independent acceptance check over each normalized observation.

    Does not trust a successful correlation alone or use missing data as zero.
    The two checks in a trial are distinct logical observations, not proof of
    elapsed-time stability or live monitoring independence.
    """
    if report["status"] != "available" or report["missing_or_stale_providers"]:
        return False
    rows = report["observations"]
    if len(rows) != len(PROVIDERS):
        return False
    seen = set()
    reference = parse_utc(report["as_of"])
    for entry in rows:
        row = entry.get("data")
        if entry["status"] != "available" or row is None:
            return False
        provider = row["provider"]
        if (provider not in PROVIDERS or provider in seen
                or row["scope"] != SCOPES[provider] or row["resource_id"] != IDS[provider]
                or row["status"] != "healthy" or not row["p95_ms"] < THRESHOLD_MS
                or not timedelta(0) <= reference - parse_utc(row["observed_at"]) <= timedelta(minutes=10)):
            return False
        seen.add(provider)
    return seen == set(PROVIDERS)


def observe(fed, lab, fault, affected, offset):
    at = REFERENCE + timedelta(minutes=offset)
    lab.inject(fault, affected, at)
    return fed.correlate(utc(at))


def run_trial(name, *, allow_local_faults=False):
    if allow_local_faults is not True:
        raise ValueError("explicit_local_fault_opt_in_required")
    if name not in SCENARIOS:
        raise ValueError("unknown_scenario")
    spec = SCENARIOS[name]
    lab = SyntheticLab()
    fed = Federation({p: LabAdapter(p, lab) for p in PROVIDERS})
    started = datetime.now(timezone.utc).isoformat()
    try:
        baseline = observe(fed, lab, None, (), 0)
        incident = observe(fed, lab, spec.fault, spec.affected, 1)
        detected = (
            not healthy(incident)
            and incident["status"] == ("incomplete" if spec.missing else "available")
            and tuple(incident["missing_or_stale_providers"]) == spec.missing
            and tuple(incident["investigation_candidates"]) == spec.candidates
            and incident["causality"] == "not_established"
            and incident["action"] == "human_review_only"
        )
        recovery = [observe(fed, lab, fault, spec.affected, index)
                    for index, fault in enumerate(spec.recovery_faults, start=2)]
        recovery_checks = [healthy(report) for report in recovery]
        verified = all(recovery_checks)
        expected_checks = [fault is None for fault in spec.recovery_faults]
        passed = healthy(baseline) and detected and recovery_checks == expected_checks
        result = {
            "schema_version": 1, "trial_id": str(uuid.uuid4()),
            "classification": "synthetic-local", "scenario": name,
            "started_at": started, "baseline_healthy": healthy(baseline),
            "fault_detected_as_expected": detected,
            "recovery_checks": recovery_checks,
            "recovery_status": "verified" if verified else "verification_failed",
            "expected_recovery_checks": expected_checks,
            "experiment_passed": passed,
            "causality": "not_established", "action": "human_review_only",
            "human_interventions": None, "agent_evaluation": "not_run",
            "baseline": baseline, "incident": incident, "recovery": recovery,
        }
    finally:
        lab.clear()
    result["cleanup_complete"] = lab.fault is None and not lab.affected
    result["finished_at"] = datetime.now(timezone.utc).isoformat()
    return result


def run_suite(repeat=1, *, allow_local_faults=False):
    if type(repeat) is not int or not 1 <= repeat <= 10:
        raise ValueError("repeat_must_be_1_to_10")
    trials = [run_trial(name, allow_local_faults=allow_local_faults)
              for _ in range(repeat) for name in SCENARIOS]
    return {
        "classification": "synthetic-local",
        "trials": trials, "trial_count": len(trials),
        "passed_count": sum(t["experiment_passed"] and t["cleanup_complete"] for t in trials),
        "verified_recovery_count": sum(t["recovery_status"] == "verified" for t in trials),
        "failed_verification_count": sum(t["recovery_status"] == "verification_failed" for t in trials),
        "agent_evaluation": "not_run",
    }
