import unittest
from agent.policy import evaluate


class PolicyTests(unittest.TestCase):
    def test_read(self):
        self.assertEqual(evaluate('query_logs', 'production', True), 'ALLOWED')

    def test_out_of_scope(self):
        self.assertEqual(evaluate('query_logs', 'production'), 'DENIED')

    def test_staging(self):
        self.assertEqual(evaluate('restart_workload', 'staging', True), 'ALLOWED')

    def test_production_requires_approval(self):
        self.assertEqual(evaluate('rollback_deployment', 'production', True), 'APPROVAL_REQUIRED')

    def test_approved(self):
        self.assertEqual(evaluate('rollback_deployment', 'production', True, True), 'ALLOWED')

    def test_forbidden_even_approved(self):
        for action in ('delete_resources', 'modify_database', 'modify_firewall', 'unknown'):
            with self.subTest(action=action):
                self.assertEqual(evaluate(action, 'production', True, True), 'DENIED')

    def test_unknown_environment(self):
        self.assertEqual(evaluate('query_logs', 'unknown', True), 'DENIED')

    def test_untrusted_truthy_values(self):
        self.assertEqual(evaluate('query_logs', 'production', 'true'), 'DENIED')
        self.assertEqual(evaluate('rollback_deployment', 'production', True, 'true'), 'APPROVAL_REQUIRED')
