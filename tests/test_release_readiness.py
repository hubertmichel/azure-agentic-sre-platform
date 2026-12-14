import unittest

from tools.release_readiness import evaluate, GATES, LOCAL
from tools.reference_demo import run

COMMIT = "a" * 40


def record(gate, **changes):
    return {"gate": gate, "status": "pass", "commit": COMMIT,
            "reviewer": "example-reviewer", "evidence_ref": "example-ref",
            "classification": "local-ci" if gate in LOCAL else "live-observed",
            **changes}


def manifest(records):
    return {"commit": COMMIT, "records": records}


class ReleaseReadinessTests(unittest.TestCase):
    def test_empty_manifest_blocks(self):
        result = evaluate(manifest([]))
        self.assertFalse(result["local_candidate_ready"])
        self.assertFalse(result["stable_review_eligible"])
        self.assertEqual(len(result["unverified"]), len(GATES))

    def test_local_checks_do_not_validate_azure(self):
        result = evaluate(manifest([record(g) for g in LOCAL]))
        self.assertTrue(result["local_candidate_ready"])
        self.assertFalse(result["stable_review_eligible"])

    def test_all_reported_pass_eligible_for_review_only(self):
        result = evaluate(manifest([record(g) for g in GATES]))
        self.assertTrue(result["stable_review_eligible"])
        self.assertIn("cannot authenticate", result["limitations"])

    def test_failed_live_gate_blocks_stable(self):
        rows = [record(g, status="fail" if g == "azure-identity" else "pass") for g in GATES]
        result = evaluate(manifest(rows))
        self.assertTrue(result["local_candidate_ready"])
        self.assertFalse(result["stable_review_eligible"])
        self.assertEqual(result["failed"], ["azure-identity"])

    def test_failed_local_gate_blocks_both(self):
        rows = [record(g, status="fail" if g == "local-mcp" else "pass") for g in GATES]
        result = evaluate(manifest(rows))
        self.assertFalse(result["local_candidate_ready"])
        self.assertFalse(result["stable_review_eligible"])

    def test_other_commit_rejected(self):
        with self.assertRaises(ValueError):
            evaluate(manifest([record("local-mcp", commit="b" * 40)]))

    def test_synthetic_live_evidence_rejected(self):
        with self.assertRaises(ValueError):
            evaluate(manifest([record("azure-deployment", classification="local-ci")]))

    def test_duplicate_gate_rejected(self):
        with self.assertRaises(ValueError):
            evaluate(manifest([record("local-mcp"), record("local-mcp")]))

    def test_missing_review_rejected(self):
        with self.assertRaises(ValueError):
            evaluate(manifest([record("local-mcp", evidence_ref=None)]))

    def test_invalid_commit(self):
        with self.assertRaises(ValueError):
            evaluate({"commit": "main", "records": []})

    def test_invalid_gate(self):
        with self.assertRaises(ValueError):
            evaluate(manifest([record("unknown")]))


class DemoTests(unittest.TestCase):
    def test_reference_demo(self):
        result = run()
        self.assertTrue(result["passed"])
        self.assertEqual(result["chaos"]["trial_count"], 7)
        self.assertEqual(result["chaos"]["failed_verification_count"], 2)
        self.assertEqual(result["live_agent_evaluation"], "not_run")
        self.assertEqual(result["assessment_example"]["benchmark"]["classification"], "synthetic-example")

    def test_repeat_limit(self):
        with self.assertRaises(ValueError):
            run(11)
