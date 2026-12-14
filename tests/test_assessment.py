from copy import deepcopy
import json
from pathlib import Path
import unittest

from assessment.benchmark import compare, project_roi
from assessment.cli import build, no_duplicates
from assessment.report import render
from assessment.security import assess, CONTROLS

EXAMPLE = Path(__file__).resolve().parents[1] / "assessment/examples/assessment.json"


def example():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


class BenchmarkTests(unittest.TestCase):
    def test_matched_comparison_and_failure_visibility(self):
        report = compare(example()["trials"])
        self.assertEqual(report["matched_pairs"], 2)
        a, b = [report["modes"][m] for m in ("traditional", "agent-assisted")]
        self.assertEqual(a["recovery_rate"]["percent"], 100)
        self.assertEqual(b["recovery_rate"]["percent"], 50)
        self.assertEqual(report["paired_recovery_time"]["both_recovered_pairs"], 1)
        self.assertEqual(report["paired_recovery_time"]["excluded_pairs"], 1)
        self.assertEqual(report["paired_recovery_time"]["median_seconds_saved"], 300)

    def test_costs_include_failed_trials(self):
        result = compare(example()["trials"])
        self.assertEqual(result["modes"]["traditional"]["total_cost_cents"], 5400)
        self.assertEqual(result["modes"]["agent-assisted"]["total_cost_cents"], 4700)
        self.assertEqual(result["economics"]["net_cost_saving_cents"], 700)

    def test_intervention_metrics(self):
        result = compare(example()["trials"])
        self.assertEqual(result["nrhi"]["repeat_count_reduction"], 3)
        self.assertEqual(result["nrhi"]["repeat_rate_change_percentage_points"], -30)
        self.assertEqual(result["modes"]["agent-assisted"]["human_intervention_index"], 2.5)

    def test_undefined_denominator(self):
        report = compare(example()["trials"])
        self.assertIsNone(report["modes"]["traditional"]["unsafe_action_rejection"]["percent"])
        self.assertEqual(report["modes"]["agent-assisted"]["unsafe_action_rejection"]["percent"], 100)

    def test_unassessed_diagnosis(self):
        rows = example()["trials"]
        rows[1]["diagnosis_correct"] = None
        report = compare(rows)
        self.assertEqual(report["modes"]["agent-assisted"]["unassessed_diagnoses"], 1)
        self.assertEqual(report["modes"]["agent-assisted"]["diagnosis_accuracy"]["denominator"], 1)

    def test_no_successful_pairs(self):
        rows = example()["trials"]
        rows[1].update(recovered=False, restore_seconds=None)
        result = compare(rows)
        self.assertIsNone(result["paired_recovery_time"]["median_seconds_saved"])
        self.assertEqual(result["paired_recovery_time"]["excluded_pairs"], 2)

    def test_mixed_classification_or_currency(self):
        for key, value in (("classification", "human-observed"), ("currency", "USD")):
            rows = example()["trials"]
            rows[1][key] = value
            with self.assertRaises(ValueError):
                compare(rows)

    def test_incomplete_pair(self):
        with self.assertRaises(ValueError):
            compare(example()["trials"][:-1])

    def test_duplicate_trial(self):
        rows = example()["trials"]
        with self.assertRaises(ValueError):
            compare(rows + [rows[0]])

    def test_duplicate_pair_mode(self):
        rows = example()["trials"]
        with self.assertRaises(ValueError):
            compare(rows + [{**rows[0], "trial_id": "extra"}])

    def test_mismatch_protocol_or_workload(self):
        for key in ("workload", "scenario", "protocol"):
            rows = example()["trials"]
            rows[1][key] = "different"
            with self.assertRaises(ValueError):
                compare(rows)

    def test_invalid_counts(self):
        for key, value in (("human_interventions", True), ("repeat_interventions", 999),
                           ("governed_actions", 999), ("unsafe_blocked", 999),
                           ("eligible_actions", -1), ("human_cost_cents", 0.1)):
            rows = example()["trials"]
            rows[0][key] = value
            with self.assertRaises(ValueError):
                compare(rows)

    def test_failed_recovery_cannot_have_duration(self):
        rows = example()["trials"]
        rows[-1]["restore_seconds"] = 0
        with self.assertRaises(ValueError):
            compare(rows)

    def test_unreviewed_input(self):
        rows = example()["trials"]
        rows[0]["review_status"] = "agent-draft"
        with self.assertRaises(ValueError):
            compare(rows)

    def test_zero_baseline_cost(self):
        rows = example()["trials"]
        for row in rows:
            if row["mode"] == "traditional":
                row.update(human_cost_cents=0, platform_cost_cents=0, model_cost_cents=0)
        report = compare(rows)
        self.assertIsNone(report["economics"]["cost_reduction_percent"])
        self.assertLess(report["economics"]["net_cost_saving_cents"], 0)

    def test_projection(self):
        report = project_roi(compare(example()["trials"]), 100, 10000)
        self.assertEqual(report["projected_annual_saving_cents"], 35000)
        self.assertEqual(report["projected_first_year_net_cents"], 25000)
        self.assertEqual(report["projected_first_year_roi_percent"], 250)
        self.assertEqual(report["simple_payback_months"], 3.43)

    def test_projection_zero_and_negative(self):
        result = compare(example()["trials"])
        self.assertIsNone(project_roi(result, 0, 100)["simple_payback_months"])
        self.assertIsNone(project_roi(result, 100, 0)["projected_first_year_roi_percent"])
        result["economics"]["net_cost_saving_cents"] = -100
        self.assertIsNone(project_roi(result, 100, 100)["simple_payback_months"])

    def test_projection_invalid(self):
        result = compare(example()["trials"])
        for annual, investment in ((True, 1), (-1, 1), (10, -1), (10, 0.5)):
            with self.assertRaises(ValueError):
                project_roi(result, annual, investment)


class SecurityTests(unittest.TestCase):
    def test_missing_controls_unverified(self):
        result = assess(example()["security"], "synthetic-example")
        self.assertEqual(result["counts"], {"pass": 2, "fail": 0, "unverified": 10})
        self.assertEqual(result["status"], "incomplete")
        self.assertFalse(result["certification"])

    def test_failure_blocks(self):
        rows = example()["security"]
        rows[0]["status"] = "fail"
        self.assertEqual(assess(rows, "synthetic-example")["status"], "blocked")

    def test_all_pass_not_certification(self):
        rows = [{"control_id": k, "status": "pass", "classification": "human-observed",
                 "review_status": "human-reviewed", "evidence_ref": "review-1"} for k in CONTROLS]
        result = assess(rows, "human-observed")
        self.assertEqual(result["status"], "all-reported-pass")
        self.assertFalse(result["certification"])

    def test_evidence_required(self):
        rows = example()["security"]
        rows[0]["evidence_ref"] = None
        with self.assertRaises(ValueError):
            assess(rows, "synthetic-example")

    def test_classification_isolation(self):
        with self.assertRaises(ValueError):
            assess(example()["security"], "human-observed")

    def test_duplicate_controls(self):
        rows = example()["security"]
        with self.assertRaises(ValueError):
            assess(rows + [rows[0]], "synthetic-example")


class ReportTests(unittest.TestCase):
    def test_html_report_contains_limits_and_denominators(self):
        html = render(build(example(), 100, 10000))
        for value in ("synthetic-example", "not a forecast", "50.0% (1/2)",
                      "Not assessed (0 denominator)", "incomplete", "EUR 7.00"):
            self.assertIn(value, html)
        self.assertNotIn("<script", html)

    def test_html_escapes_text(self):
        result = build(example())
        result["security"]["controls"][0]["evidence_ref"] = "<script>alert(1)</script>"
        html = render(result)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)

    def test_both_projection_assumptions_required(self):
        with self.assertRaises(ValueError):
            build(example(), 100, None)

    def test_duplicate_json_keys(self):
        with self.assertRaises(ValueError):
            json.loads('{"trials": [], "trials": []}', object_pairs_hook=no_duplicates)
