from copy import deepcopy
import unittest
from unittest.mock import patch

from hybrid.federation import Federation
from reliability.chaos import (
    SCENARIOS, SyntheticLab, healthy, run_suite, run_trial,
)
from reliability.nrhi import summarize


def record(**changes):
    return {
        "intervention_id": "intervention-1", "incident_id": "incident-1",
        "service_id": "orders-api", "action_key": "inspect-payment-dependency",
        "category": "missing_automation", "owner": "commerce-platform",
        "classification": "synthetic-example", "review_status": "human-reviewed",
        "evidence_ref": "example-review-1", **changes,
    }


class ChaosTests(unittest.TestCase):
    def run_case(self, name):
        return run_trial(name, allow_local_faults=True)

    def test_explicit_opt_in(self):
        for flag in (False, 1, "true", None):
            with self.assertRaises(ValueError):
                run_trial("dependency-latency", allow_local_faults=flag)

    def test_unknown_scenario(self):
        with self.assertRaises(ValueError):
            self.run_case("production-network")

    def test_all_scenarios_match_expected(self):
        for name in SCENARIOS:
            with self.subTest(name=name):
                trial = self.run_case(name)
                self.assertTrue(trial["experiment_passed"])
                self.assertTrue(trial["baseline_healthy"])
                self.assertTrue(trial["fault_detected_as_expected"])
                self.assertTrue(trial["cleanup_complete"])
                self.assertIsNone(trial["human_interventions"])
                self.assertEqual(trial["agent_evaluation"], "not_run")

    def test_dependency_latency_candidates(self):
        trial = self.run_case("dependency-latency")
        self.assertEqual(trial["incident"]["investigation_candidates"],
                         ["aws:payment-api", "onprem:payment-gateway"])
        self.assertEqual(trial["incident"]["causality"], "not_established")
        self.assertEqual(trial["recovery_status"], "verified")

    def test_outage_no_false_health(self):
        report = self.run_case("provider-outage")["incident"]
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(report["missing_or_stale_providers"], ["aws"])
        self.assertIsNone(report["observations"][1]["data"])
        self.assertFalse(healthy(report))

    def test_stale_data(self):
        report = self.run_case("stale-telemetry")["incident"]
        self.assertEqual(report["missing_or_stale_providers"], ["onprem"])
        self.assertFalse(healthy(report))

    def test_malformed_identity(self):
        report = self.run_case("malformed-identity")["incident"]
        self.assertIsNone(report["observations"][1]["data"])
        self.assertFalse(healthy(report))

    def test_unknown_health(self):
        report = self.run_case("unknown-health")["incident"]
        self.assertEqual(report["missing_or_stale_providers"], ["kubernetes"])
        self.assertFalse(healthy(report))

    def test_persistent_failure_not_recovered(self):
        trial = self.run_case("persistent-outage")
        self.assertTrue(trial["experiment_passed"])
        self.assertEqual(trial["recovery_checks"], [False, False])
        self.assertEqual(trial["recovery_status"], "verification_failed")

    def test_flapping_recovery_not_verified(self):
        trial = self.run_case("flapping-recovery")
        self.assertEqual(trial["recovery_checks"], [True, False])
        self.assertEqual(trial["recovery_status"], "verification_failed")

    def test_trials_have_isolated_state(self):
        self.run_case("persistent-outage")
        next_trial = self.run_case("dependency-latency")
        self.assertTrue(next_trial["baseline_healthy"])
        self.assertEqual(next_trial["recovery_checks"], [True, True])

    def test_cleanup_on_observation_exception(self):
        original_clear = SyntheticLab.clear
        original_correlate = Federation.correlate
        observed = []
        cleared = []

        def fail_after_injection(fed, at):
            lab = fed.adapters["aws"].lab
            observed.append((lab.fault, lab.affected))
            if len(observed) == 2:
                self.assertEqual((lab.fault, lab.affected), ("outage", ("aws",)))
                raise RuntimeError("observation failed after injection")
            return original_correlate(fed, at)

        def track_clear(lab):
            before = (lab.fault, lab.affected)
            original_clear(lab)
            cleared.append((before, (lab.fault, lab.affected)))

        with patch.object(SyntheticLab, "clear", track_clear), \
                patch.object(Federation, "correlate", fail_after_injection):
            with self.assertRaisesRegex(RuntimeError, "observation failed after injection"):
                self.run_case("provider-outage")

        self.assertEqual(observed, [(None, ()), ("outage", ("aws",))])
        self.assertEqual(cleared, [(("outage", ("aws",)), (None, ()))])

    def test_independent_gate_checks_raw_health(self):
        report = self.run_case("dependency-latency")["baseline"]
        for patch_row in ({"p95_ms": 500}, {"status": "degraded"},
                          {"observed_at": "2026-01-01T10:00:00Z"}):
            changed = deepcopy(report)
            changed["observations"][0]["data"].update(patch_row)
            self.assertFalse(healthy(changed))

    def test_independent_gate_rejects_duplicate_provider(self):
        report = self.run_case("dependency-latency")["baseline"]
        report["observations"][1] = deepcopy(report["observations"][0])
        self.assertFalse(healthy(report))

    def test_fixture_provenance(self):
        report = self.run_case("dependency-latency")["baseline"]
        self.assertTrue(all(r["source"] == "fixture" for r in report["observations"]))

    def test_repeat_suite(self):
        result = run_suite(2, allow_local_faults=True)
        self.assertEqual(result["trial_count"], 14)
        self.assertEqual(result["passed_count"], 14)
        self.assertEqual(result["verified_recovery_count"], 10)
        self.assertEqual(result["failed_verification_count"], 4)
        self.assertEqual(len({t["trial_id"] for t in result["trials"]}), 14)

    def test_repeat_bounds(self):
        for count in (0, 11, True, 1.5):
            with self.assertRaises(ValueError):
                run_suite(count, allow_local_faults=True)


class NRHITests(unittest.TestCase):
    def test_distinct_incidents_generate_candidate(self):
        report = summarize([record(), record(intervention_id="intervention-2",
                                              incident_id="incident-2")])
        self.assertEqual(report["unique_interventions"], 2)
        candidate = report["improvement_candidates"][0]
        self.assertEqual(candidate["repeated_incident_count"], 1)
        self.assertEqual(candidate["status"], "draft-for-human-review")
        self.assertFalse(report["automatic_actions"])

    def test_exact_duplicate_is_idempotent(self):
        report = summarize([record(), record()])
        self.assertEqual(report["unique_interventions"], 1)
        self.assertEqual(report["improvement_candidates"], [])

    def test_conflicting_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            summarize([record(), record(incident_id="incident-2")])

    def test_same_incident_not_recurrence(self):
        report = summarize([record(), record(intervention_id="intervention-2")])
        self.assertEqual(report["groups"][0]["intervention_count"], 2)
        self.assertEqual(report["groups"][0]["distinct_incidents"], 1)
        self.assertEqual(report["improvement_candidates"], [])

    def test_review_required(self):
        with self.assertRaises(ValueError):
            summarize([record(review_status="agent-draft")])

    def test_classification_not_mixed(self):
        report = summarize([record(), record(intervention_id="intervention-2",
                           incident_id="incident-2", classification="human-observed")])
        self.assertEqual(len(report["groups"]), 2)
        self.assertEqual(report["improvement_candidates"], [])

    def test_exception_not_automation_candidate(self):
        report = summarize([record(category="legitimate_exception"),
                            record(intervention_id="intervention-2", incident_id="incident-2",
                                   category="legitimate_exception")])
        self.assertEqual(report["groups"][0]["repeated_incident_count"], 1)
        self.assertEqual(report["improvement_candidates"], [])

    def test_owner_boundary(self):
        report = summarize([record(), record(intervention_id="intervention-2",
                                              incident_id="incident-2", owner="other-team")])
        self.assertEqual(len(report["groups"]), 2)
        self.assertEqual(report["improvement_candidates"], [])

    def test_invalid_records(self):
        for row in (record(category="unknown"), record(evidence_ref="https://private.example"),
                    record(extra="x"), record(owner=123), None):
            with self.subTest(row=row), self.assertRaises(ValueError):
                summarize([row])

    def test_bounded_input(self):
        for rows in ({}, [record()] * 1001):
            with self.assertRaises(ValueError):
                summarize(rows)
