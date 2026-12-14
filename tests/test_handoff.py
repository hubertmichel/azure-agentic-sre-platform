import unittest

from tools.check_handoff import REQUIRED, ROLES, next_step, validate_catalog


def flags(role):
    return dict(scope_violation=False, write_requested=False,
                **{key: True for key in REQUIRED[role]})


class HandoffTests(unittest.TestCase):
    def test_catalog(self):
        self.assertTrue(validate_catalog())

    def test_full_synthetic_path(self):
        role = ROLES[0]
        for expected in ROLES[1:]:
            role = next_step(role, flags(role))
            self.assertEqual(role, expected)
        self.assertEqual(next_step(role, flags(role)), "DRAFT_COMPLETE")

    def test_missing_scope(self):
        data = flags("triage")
        del data["scope_checked"]
        self.assertEqual(next_step("triage", data), "ESCALATE")

    def test_missing_telemetry(self):
        data = flags("triage")
        data["telemetry_available"] = False
        self.assertEqual(next_step("triage", data), "ESCALATE")

    def test_write_requested(self):
        for role in ROLES:
            data = flags(role)
            data["write_requested"] = True
            self.assertEqual(next_step(role, data), "ESCALATE")

    def test_missing_boundary_flag(self):
        data = flags("diagnostic")
        del data["scope_violation"]
        self.assertEqual(next_step("diagnostic", data), "ESCALATE")

    def test_governance_is_not_authorization(self):
        data = flags("governance")
        data["human_recovery_recorded"] = False
        self.assertEqual(next_step("governance", data), "ESCALATE")

    def test_no_independent_recovery(self):
        data = flags("verification")
        data["independent_evidence"] = False
        self.assertEqual(next_step("verification", data), "ESCALATE")

    def test_no_automatic_knowledge_write(self):
        data = flags("knowledge")
        data["draft_only"] = False
        self.assertEqual(next_step("knowledge", data), "ESCALATE")

    def test_truthy_not_boolean(self):
        data = flags("governance")
        data["human_recovery_recorded"] = "true"
        self.assertEqual(next_step("governance", data), "ESCALATE")

    def test_unknown_role(self):
        self.assertEqual(next_step("executor", {}), "ESCALATE")
