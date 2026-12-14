import unittest

from enterprise_mcp import catalog

START = "2026-01-01T10:00:00Z"
END = "2026-01-01T10:30:00Z"


class CatalogTests(unittest.TestCase):
    def test_service_owner(self):
        r = catalog.get_service("orders-api")
        self.assertEqual(r["data"]["owner"], "commerce-platform")
        self.assertEqual(r["classification"], "synthetic")

    def test_configuration(self):
        self.assertEqual(catalog.get_configuration("orders-api")["data"]["hosting"], "local Docker Compose")

    def test_runbook(self):
        self.assertEqual(catalog.get_runbooks("orders-api")["data"][0]["id"], "deployment-regression")

    def test_denied_service_all_tools(self):
        for name in catalog.TOOLS:
            with self.subTest(name=name), self.assertRaises(ValueError):
                args = ["../other-tenant"]
                if name in ("get_deployment_history", "get_external_observations"):
                    args += [START, END]
                getattr(catalog, name)(*args)

    def test_deployments(self):
        r = catalog.get_deployment_history("orders-api", START, END)
        self.assertEqual(r["returned"], 3)
        self.assertEqual(r["data"][1]["delay_ms"], 3000)

    def test_observations(self):
        r = catalog.get_external_observations("orders-api", START, END)
        self.assertEqual(r["returned"], 3)
        self.assertEqual(r["data"][1]["p95_ms"], 3120)
        self.assertEqual(r["classification"], "synthetic")

    def test_half_open_window(self):
        r = catalog.get_deployment_history("orders-api", START, "2026-01-01T10:10:00Z")
        self.assertEqual(r["returned"], 1)

    def test_empty_window_is_not_healthy(self):
        r = catalog.get_external_observations("orders-api", "2026-01-01T11:00:00Z", "2026-01-01T12:00:00Z")
        self.assertEqual(r["status"], "no_data")
        self.assertEqual(r["data"], [])

    def test_invalid_windows(self):
        for a, b in [(END, START), (START, START), (START, "2026-01-03T00:00:00Z"),
                     ("2026-01-01", END), ("2026-02-30T00:00:00Z", END)]:
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                catalog.get_external_observations("orders-api", a, b)

    def test_exactly_read_only_tools(self):
        self.assertEqual(catalog.TOOLS, {"get_service", "get_configuration", "get_runbooks",
                                        "get_deployment_history", "get_external_observations"})
