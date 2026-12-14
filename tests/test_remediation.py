import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from remediation.control import ControlPlane, Rejected, TARGET, OPERATION
from remediation.server import make_server, validate_tokens, ROLES


def proposal(identifier=None, generation=1, **overrides):
    return {"id": identifier or str(uuid.uuid4()), "target": TARGET,
            "operation": OPERATION, "expected_generation": generation, **overrides}


def reference(action):
    return {"id": action["id"], "digest": action["digest"]}


class ControlTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.now = 1000
        self.path = Path(self.temp.name) / "test.sqlite3"
        self.control = ControlPlane(self.path, clock=lambda: self.now)

    def approved(self):
        action = self.control.propose(proposal())
        return self.control.approve(reference(action))

    def test_denies_unknown_target_and_operation(self):
        for item in (proposal(target="production"), proposal(operation="delete_resource")):
            with self.assertRaises(Rejected):
                self.control.propose(item)

    def test_denies_parameter_injection(self):
        with self.assertRaises(Rejected):
            self.control.propose(proposal(parameters={"delay_ms": 100}))
        with self.assertRaises(Rejected):
            self.control.propose(proposal(generation=True))

    def test_requires_approval(self):
        action = self.control.propose(proposal())
        with self.assertRaisesRegex(Rejected, "approval_required"):
            self.control.execute(reference(action))
        self.assertEqual(self.control.state()["delay_ms"], 3000)

    def test_digest_binding(self):
        action = self.control.propose(proposal())
        with self.assertRaisesRegex(Rejected, "digest_mismatch"):
            self.control.approve({"id": action["id"], "digest": "tampered"})

    def test_expired_proposal(self):
        action = self.control.propose(proposal())
        self.now += 301
        with self.assertRaisesRegex(Rejected, "expired"):
            self.control.approve(reference(action))

    def test_expired_approval(self):
        action = self.approved()
        self.now += 301
        with self.assertRaisesRegex(Rejected, "expired"):
            self.control.execute(reference(action))

    def test_emergency_stop(self):
        action = self.approved()
        with self.assertRaisesRegex(Rejected, "execution_disabled"):
            self.control.execute(reference(action), stopped=True)

    def test_replay_and_restart(self):
        action = self.approved()
        result = self.control.execute(reference(action))
        self.assertEqual(result["execution_generation"], 2)
        restarted = ControlPlane(self.path, clock=lambda: self.now)
        self.assertEqual(restarted.execute(reference(action))["status"], "executed")
        self.assertEqual(restarted.state()["generation"], 2)
        self.assertEqual(sum(e["event"] == "executed" for e in restarted.audit_events()), 1)

    def test_idempotency_conflict(self):
        item = proposal()
        first = self.control.propose(item)
        self.assertEqual(first["digest"], self.control.propose(item)["digest"])
        with self.assertRaisesRegex(Rejected, "idempotency_conflict"):
            self.control.propose({**item, "expected_generation": 2})

    def test_stale_generation(self):
        with self.assertRaisesRegex(Rejected, "stale_generation"):
            self.control.propose(proposal(generation=2))

    def test_concurrent_proposals(self):
        actions = [self.approved(), self.approved()]
        def execute(action):
            try:
                return self.control.execute(reference(action))["status"]
            except Rejected as exc:
                return str(exc)
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(execute, actions))
        self.assertCountEqual(outcomes, ["executed", "stale_generation_or_state"])
        self.assertEqual(self.control.state()["generation"], 2)

    def test_verification_separate(self):
        action = self.approved()
        with self.assertRaises(Rejected):
            self.control.verify({"id": action["id"], "generation": 1, "samples_ms": [10, 10, 10]})
        executed = self.control.execute(reference(action))
        self.assertEqual(executed["status"], "executed")
        with self.assertRaisesRegex(Rejected, "stale_verification"):
            self.control.verify({"id": action["id"], "generation": 1, "samples_ms": [10, 10, 10]})
        result = self.control.verify({"id": action["id"], "generation": 2, "samples_ms": [10, 11, 12]})
        self.assertEqual(result["status"], "verified")

    def test_verification_failure(self):
        action = self.approved()
        self.control.execute(reference(action))
        result = self.control.verify({"id": action["id"], "generation": 2, "samples_ms": [10, 500, 12]})
        self.assertEqual(result["status"], "verification_failed")
        with self.assertRaises(Rejected):
            self.control.verify({"id": action["id"], "generation": 2, "samples_ms": [10, 11, 12]})

    def test_invalid_samples(self):
        action = self.approved()
        self.control.execute(reference(action))
        for samples in ([1, 2], [1, 2, True], [1, 2, float("nan")], [1, 2, 10**400]):
            with self.subTest(samples=len(samples)), self.assertRaises(Rejected):
                self.control.verify({"id": action["id"], "generation": 2, "samples_ms": samples})


class HTTPTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.control = ControlPlane(Path(temp.name) / "http.sqlite3")
        self.tokens = {role: str(i) * 43 for i, role in enumerate(ROLES, 1)}
    def start_server(self, **kwargs):
        server = make_server(self.control, self.tokens, port=0, **kwargs)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(self.stop, server, thread)
        self.base = f"http://127.0.0.1:{server.server_port}"

    def stop(self, server, thread):
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    def call(self, role, path, body=None):
        headers = {}
        if role:
            headers["Authorization"] = "Bearer " + self.tokens[role]
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(self.base + path, data=data, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read())

    def test_distinct_tokens(self):
        with self.assertRaises(ValueError):
            validate_tokens({role: "x" * 43 for role in ROLES})

    def test_authentication_and_role_boundary(self):
        self.start_server(stopped=False)
        self.assertEqual(self.call(None, "/state")[0], 401)
        _, action = self.call("proposer", "/propose", proposal())
        self.assertEqual(self.call("proposer", "/approve", reference(action))[0], 403)
        self.assertEqual(self.call("executor", "/execute", reference(action))[0], 403)
        self.assertEqual(self.call("proposer", "/audit")[0], 403)

    def test_default_gateway_blocks_execution(self):
        self.start_server()
        _, action = self.call("proposer", "/propose", proposal())
        self.assertEqual(self.call("approver", "/approve", reference(action))[0], 200)
        self.assertEqual(self.call("executor", "/execute", reference(action)),
                         (403, {"error": "execution_disabled"}))
        self.assertEqual(self.control.state()["generation"], 1)
        self.assertEqual(self.control.state()["delay_ms"], 3000)
        self.assertEqual(self.control.get(action["id"])["status"], "approved")
        self.assertTrue(any(e["event"] == "rejected" and e["actor"] == "executor"
                            and e["detail"] == "execution_disabled" for e in self.control.audit_events()))

    def test_malformed_digests_are_rejected_and_audited(self):
        self.start_server(stopped=False)
        _, action = self.call("proposer", "/propose", proposal())
        invalid = ["\ud800", "a" * 63, "A" * 64, "g" * 64, "0" * 64, None, 123, []]
        for role, route, expected_status in [("approver", "/approve", "proposed"),
                                             ("executor", "/execute", "approved")]:
            if role == "executor":
                self.assertEqual(self.call("approver", "/approve", reference(action))[0], 200)
            for digest in invalid:
                with self.subTest(role=role, digest=repr(digest)):
                    self.assertEqual(self.call(role, route, {"id": action["id"], "digest": digest}),
                                     (403, {"error": "digest_mismatch"}))
                    self.assertEqual(self.control.get(action["id"])["status"], expected_status)
            rejected = [e for e in self.control.audit_events() if e["event"] == "rejected"
                        and e["actor"] == role and e["detail"] == "digest_mismatch"]
            self.assertEqual(len(rejected), len(invalid))
        self.assertEqual(self.control.state()["generation"], 1)
        self.assertEqual(self.control.state()["delay_ms"], 3000)
        self.assertEqual(self.call("executor", "/execute", reference(action))[1]["status"], "executed")

    def test_end_to_end_real_local_probe(self):
        self.start_server(stopped=False)
        start = time.monotonic()
        status, degraded = self.call("verifier", "/probe")
        self.assertEqual(status, 200)
        self.assertEqual(degraded["generation"], 1)
        self.assertGreaterEqual(time.monotonic() - start, 2.8)
        _, action = self.call("proposer", "/propose", proposal())
        self.assertEqual(self.call("approver", "/approve", reference(action))[0], 200)
        self.assertEqual(self.call("executor", "/execute", reference(action))[1]["status"], "executed")
        samples = []
        for _ in range(3):
            start = time.monotonic()
            status, probe = self.call("verifier", "/probe")
            samples.append((time.monotonic() - start) * 1000)
            self.assertEqual(status, 200)
            self.assertEqual(probe["generation"], 2)
        self.assertEqual(self.call("verifier", "/verify", {"id": action["id"],
            "generation": 2, "samples_ms": samples})[1]["status"], "verified")
        events = self.call("approver", "/audit")[1]
        self.assertTrue({"proposed", "approved", "executed", "verified"}.issubset({e["event"] for e in events}))
