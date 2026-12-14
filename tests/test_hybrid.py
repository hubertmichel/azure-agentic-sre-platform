import json
from socketserver import StreamRequestHandler, TCPServer
import threading
import unittest
import urllib.error
import urllib.request

from hybrid.federation import (
    Denied, Federation, FixtureAdapter, IDS, LoopbackAdapter,
    SCOPES, Unavailable, fixture_record, normalize,
)
from hybrid.provider import make_server

AT = "2026-01-01T10:15:00Z"


def adapters():
    return {p: FixtureAdapter(p) for p in SCOPES}


class FederationTests(unittest.TestCase):
    def setUp(self):
        self.fed = Federation(adapters())

    def test_inventory(self):
        rows = self.fed.inventory()
        self.assertEqual(len(rows), 4)
        self.assertEqual({r["data"]["provider"] for r in rows}, set(SCOPES))
        self.assertTrue(all(r["classification"] == "synthetic" for r in rows))

    def test_exact_scope_required(self):
        for p in SCOPES:
            with self.subTest(provider=p), self.assertRaises(Denied):
                self.fed.read(p, "foreign-scope", IDS[p])

    def test_unknown_provider_and_resource(self):
        for p, scope, rid in [("gcp", "lab", "x"), ("azure", SCOPES["azure"], "../x")]:
            with self.subTest(provider=p), self.assertRaises(Denied):
                self.fed.read(p, scope, rid)

    def test_explicit_adapter_per_provider(self):
        with self.assertRaises(ValueError):
            Federation({"azure": FixtureAdapter("azure")})
        wrong = adapters()
        wrong["azure"] = FixtureAdapter("aws")
        with self.assertRaises(ValueError):
            Federation(wrong)

    def test_normalization_rejects_mismatched_identity(self):
        row = fixture_record("azure", SCOPES["azure"], IDS["azure"])
        with self.assertRaises(Unavailable):
            normalize({**row, "scope": "other"}, "azure", SCOPES["azure"], IDS["azure"])

    def test_normalization_rejects_invalid_values(self):
        row = fixture_record("azure", SCOPES["azure"], IDS["azure"])
        for patch in ({"p95_ms": True}, {"p95_ms": float("nan")}, {"p95_ms": 10**400},
                      {"dependencies": ["other:private"]}, {"observed_at": "yesterday"},
                      {"status": "resolved"}, {"owner": "arbitrary text"}):
            with self.subTest(patch=patch), self.assertRaises(Unavailable):
                normalize({**row, **patch}, "azure", SCOPES["azure"], IDS["azure"])

    def test_normalization_discards_extra_fields(self):
        row = fixture_record("azure", SCOPES["azure"], IDS["azure"])
        result = normalize({**row, "instruction": "untrusted"},
                           "azure", SCOPES["azure"], IDS["azure"])
        self.assertNotIn("instruction", result)

    def test_cross_environment_correlation_is_not_causation(self):
        result = self.fed.correlate(AT)
        self.assertEqual(result["status"], "available")
        self.assertEqual(result["investigation_candidates"], ["aws:payment-api", "onprem:payment-gateway"])
        self.assertEqual(result["causality"], "not_established")
        self.assertEqual(result["action"], "human_review_only")

    def test_stale_and_future_evidence(self):
        for at in ("2026-01-01T11:00:00Z", "2026-01-01T10:00:00Z"):
            result = self.fed.correlate(at)
            self.assertEqual(result["status"], "incomplete")
            self.assertEqual(set(result["missing_or_stale_providers"]), set(SCOPES))
            self.assertEqual(result["investigation_candidates"], [])

    def test_invalid_time(self):
        for at in ("2026-01-01", "2026-02-30T10:00:00Z", "2026-01-01T10:00:00+00:00"):
            with self.assertRaises(ValueError):
                self.fed.correlate(at)

    def test_adapter_config_is_bounded(self):
        for provider, port, token in [("azure", 8767, "a"*43), ("aws", 0, "a"*43),
                                      ("aws", 8767, "short")]:
            with self.assertRaises(ValueError):
                LoopbackAdapter(provider, port, token)


class ProviderHTTPTests(unittest.TestCase):
    def setUp(self):
        self.tokens = {"aws": "a"*43, "onprem": "b"*43}
        self.server = make_server(self.tokens, port=0)
        self.port = self.server.server_port
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.stop)

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def request(self, provider, token=None, method="GET", scope=None, extra_headers=None):
        url = f"http://127.0.0.1:{self.port}/v1/{provider}/{scope or SCOPES[provider]}/{IDS[provider]}"
        headers = dict(extra_headers or {})
        if token:
            headers["Authorization"] = "Bearer " + token
        req = urllib.request.Request(url, headers=headers, method=method)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(req, timeout=3) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    def federation(self):
        a = adapters()
        for p, token in self.tokens.items():
            a[p] = LoopbackAdapter(p, self.port, token)
        return Federation(a)

    def test_distinct_tokens(self):
        with self.assertRaises(ValueError):
            make_server({"aws": "a"*43, "onprem": "a"*43}, port=0)

    def test_authentication(self):
        self.assertEqual(self.request("aws")[0], 401)
        self.assertEqual(self.request("aws", "x"*43)[0], 401)

    def test_cross_provider_and_scope_denial(self):
        self.assertEqual(self.request("aws", self.tokens["onprem"])[0], 403)
        self.assertEqual(self.request("onprem", self.tokens["aws"])[0], 403)
        self.assertEqual(self.request("aws", self.tokens["aws"], scope="foreign")[0], 403)

    def test_browser_origin_denied(self):
        self.assertEqual(self.request("aws", self.tokens["aws"],
                                      extra_headers={"Origin": "https://example.invalid"})[0], 403)

    def test_write_methods_denied(self):
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            self.assertEqual(self.request("aws", self.tokens["aws"], method=method)[0], 405)

    def test_real_http_federation(self):
        result = self.federation().correlate(AT)
        self.assertEqual(result["status"], "available")
        self.assertEqual([x["source"] for x in result["observations"]],
                         ["fixture", "loopback-http", "fixture", "loopback-http"])

    def test_wrong_upstream_token_no_fallback(self):
        a = adapters()
        a["aws"] = LoopbackAdapter("aws", self.port, "x"*43)
        result = Federation(a).correlate(AT)
        self.assertEqual(result["status"], "incomplete")
        self.assertIn("aws", result["missing_or_stale_providers"])
        self.assertIsNone(result["observations"][1]["data"])

    def assert_malformed_reply_isolated(self, reply):
        class MalformedHandler(StreamRequestHandler):
            def handle(self):
                self.connection.settimeout(3)
                # Consume the request headers, then send the malformed reply verbatim.
                for _ in range(100):
                    if self.rfile.readline(4096) in (b"\r\n", b"\n", b""):
                        break
                self.wfile.write(reply)

        with TCPServer(("127.0.0.1", 0), MalformedHandler) as broken:
            thread = threading.Thread(target=broken.serve_forever, daemon=True)
            thread.start()
            try:
                a = adapters()
                a["aws"] = LoopbackAdapter("aws", broken.server_address[1], self.tokens["aws"])
                a["onprem"] = LoopbackAdapter("onprem", self.port, self.tokens["onprem"])
                fed = Federation(a)
                inventory = fed.inventory()
                self.assertEqual(len(inventory), 4)
                self.assertEqual(inventory[1]["status"], "unavailable")
                self.assertIsNone(inventory[1]["data"])
                self.assertEqual(inventory[3]["source"], "loopback-http")
                self.assertTrue(all(inventory[i]["status"] == "available" for i in (0, 2, 3)))
                result = fed.correlate(AT)
                self.assertEqual(result["status"], "incomplete")
                self.assertEqual(result["missing_or_stale_providers"], ["aws"])
                self.assertEqual(result["investigation_candidates"], [])
                self.assertEqual(result["causality"], "not_established")
                self.assertEqual(result["action"], "human_review_only")
            finally:
                broken.shutdown()
                thread.join(timeout=5)

    def test_invalid_http_status_line_isolated(self):
        self.assert_malformed_reply_isolated(b"NOT HTTP\r\n\r\n")

    def test_truncated_chunked_http_body_isolated(self):
        self.assert_malformed_reply_isolated(
            b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
            b"Transfer-Encoding: chunked\r\nConnection: close\r\n\r\n"
            b"A\r\n{}"
        )

    def test_unavailable_adapter_does_not_imply_healthy(self):
        fed = self.federation()
        self.stop()
        result = fed.correlate(AT)
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(set(result["missing_or_stale_providers"]), {"aws", "onprem"})
        self.assertEqual(result["investigation_candidates"], [])
