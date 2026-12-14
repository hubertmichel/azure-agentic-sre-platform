import json
from pathlib import Path
import unittest

from tools.validate_evidence import validate


def synthetic_summary():
    return {
        "trial_id": "unit-test-only",
        "phases": {
            "baseline": {"requests": 20, "p95_ms": 100, "failure_pct": 0},
            "degraded": {"requests": 20, "p95_ms": 3100, "failure_pct": 0},
            "recovered": {"requests": 20, "p95_ms": 110, "failure_pct": 0},
        },
        "read_only_confirmed": True,
        "diagnosis_validated": True,
        "negative_test_passed": True,
        "evidence_references": ["synthetic-unit-test-only"],
    }


class EvidenceTests(unittest.TestCase):
    def test_synthetic_complete(self):
        self.assertEqual(validate(synthetic_summary()), [])

    def test_example_not_accepted(self):
        path = Path(__file__).resolve().parents[1] / "evidence" / "trial.example.json"
        self.assertTrue(validate(json.loads(path.read_text())))

    def test_missing_phase(self):
        data = synthetic_summary()
        del data["phases"]["recovered"]
        self.assertTrue(validate(data))

    def test_low_sample_count(self):
        data = synthetic_summary()
        data["phases"]["baseline"]["requests"] = 2
        self.assertTrue(validate(data))

    def test_failed_recovery(self):
        data = synthetic_summary()
        data["phases"]["recovered"]["p95_ms"] = 750
        self.assertTrue(validate(data))

    def test_no_diagnosis(self):
        data = synthetic_summary()
        data["diagnosis_validated"] = False
        self.assertTrue(validate(data))

    def test_invalid_values(self):
        data = synthetic_summary()
        data["phases"]["baseline"]["p95_ms"] = float("nan")
        data["phases"]["degraded"]["requests"] = True
        data["read_only_confirmed"] = "true"
        self.assertTrue(validate(data))
