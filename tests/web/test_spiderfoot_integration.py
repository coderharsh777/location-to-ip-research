"""Mocked tests for the manually initiated SpiderFoot 4.0 interface."""

import json
import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from web.backend.app import app
from web.backend.spiderfoot_integration import _SPIDERFOOT_SCANS, _SPIDERFOOT_SCANS_LOCK


class FakeResponse:
    status = 200

    def __init__(self, value):
        self.payload = json.dumps(value).encode("utf-8")

    def read(self, _limit):
        return self.payload


class FakeConnection:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def request(self, method, path, body=None, headers=None):
        self.requests.append((method, path, body, headers))

    def getresponse(self):
        return FakeResponse(self.responses.pop(0))

    def close(self):
        pass


class SpiderFootIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.environment = patch.dict(
            os.environ,
            {
                "SPIDERFOOT_ENABLED": "true",
                "SPIDERFOOT_HOME": r"D:\Tools\spiderfoot",
                "SPIDERFOOT_URL": "http://127.0.0.1:5001",
                "SPIDERFOOT_ALLOWED_TARGETS": "example.com,127.0.0.1",
            },
        )
        self.environment.start()
        with _SPIDERFOOT_SCANS_LOCK:
            _SPIDERFOOT_SCANS.clear()

    def tearDown(self):
        with _SPIDERFOOT_SCANS_LOCK:
            _SPIDERFOOT_SCANS.clear()
        self.environment.stop()

    def payload(self, **overrides):
        request = {
            "target": "example.com",
            "modules": ["sfp_whois"],
            "authorization_scope": "approved domain test",
            "authorization_confirmed": True,
        }
        request.update(overrides)
        return request

    def test_start_uses_verified_http_contract_and_explicit_module_only(self):
        connection = FakeConnection(
            [
                ["SUCCESS", "4.0.0"],
                [{"name": "sfp_whois", "descr": "WHOIS"}],
                ["SUCCESS", "scan_123"],
            ]
        )
        with patch(
            "web.backend.spiderfoot_integration.http.client.HTTPConnection",
            return_value=connection,
        ) as connection_factory:
            response = self.client.post(
                "/api/intelligence/spiderfoot/investigations",
                json=self.payload(),
            )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["scan_id"], "scan_123")
        self.assertEqual(
            [request[:2] for request in connection.requests],
            [
                ("GET", "/ping"),
                ("GET", "/modules"),
                ("POST", "/startscan"),
            ],
        )
        start_request = connection.requests[-1]
        self.assertEqual(
            start_request[3]["Content-Type"],
            "application/x-www-form-urlencoded",
        )
        form = dict(
            item.split("=", 1)
            for item in start_request[2].decode("ascii").split("&")
        )
        self.assertEqual(form["modulelist"], "sfp_whois")
        self.assertEqual(form["typelist"], "")
        self.assertEqual(form["usecase"], "")
        self.assertEqual(connection_factory.call_count, 3)
        connection_factory.assert_called_with("127.0.0.1", 5001, timeout=10)

    def test_start_requires_allowlist_authorization_and_target_compatible_module(self):
        with patch(
            "web.backend.spiderfoot_integration.http.client.HTTPConnection"
        ) as connection_factory:
            no_confirmation = self.client.post(
                "/api/intelligence/spiderfoot/investigations",
                json=self.payload(authorization_confirmed=False),
            )
            unlisted = self.client.post(
                "/api/intelligence/spiderfoot/investigations",
                json=self.payload(target="outside.example"),
            )
            cidr = self.client.post(
                "/api/intelligence/spiderfoot/investigations",
                json=self.payload(target="192.0.2.0/24", modules=["sfp_ripe"]),
            )
            unsupported_module = self.client.post(
                "/api/intelligence/spiderfoot/investigations",
                json=self.payload(modules=["sfp_sslcert"]),
            )
            mismatched_module = self.client.post(
                "/api/intelligence/spiderfoot/investigations",
                json=self.payload(target="127.0.0.1", modules=["sfp_whois"]),
            )

        self.assertEqual(no_confirmation.status_code, 403)
        self.assertEqual(unlisted.status_code, 403)
        self.assertEqual(cidr.status_code, 422)
        self.assertEqual(unsupported_module.status_code, 422)
        self.assertEqual(mismatched_module.status_code, 422)
        connection_factory.assert_not_called()

    def test_status_returns_findings_only_for_scans_started_by_dashboard(self):
        connection = FakeConnection(
            [
                ["SUCCESS", "4.0.0"],
                [{"name": "sfp_whois", "descr": "WHOIS"}],
                ["SUCCESS", "scan_123"],
                [
                    "Location-to-IP Research",
                    "example.com",
                    1700000000,
                    1700000001,
                    1700000002,
                    "FINISHED",
                    {},
                ],
                [
                    [
                        "2026-01-02 03:04:05",
                        "value &amp; text",
                        "source &amp; target",
                        "sfp_whois",
                        0.9,
                        "VISIBLE",
                        "INFO",
                        "hash",
                        False,
                        False,
                        "DOMAIN_WHOIS",
                    ]
                ],
            ]
        )
        with patch(
            "web.backend.spiderfoot_integration.http.client.HTTPConnection",
            return_value=connection,
        ):
            started = self.client.post(
                "/api/intelligence/spiderfoot/investigations",
                json=self.payload(),
            )
            result = self.client.get(
                "/api/intelligence/spiderfoot/investigations/scan_123"
            )
            unknown = self.client.get(
                "/api/intelligence/spiderfoot/investigations/not-started"
            )

        self.assertEqual(started.status_code, 200, started.text)
        self.assertEqual(result.status_code, 200, result.text)
        finding = result.json()["findings"][0]
        self.assertEqual(finding["event_type"], "DOMAIN_WHOIS")
        self.assertEqual(finding["value"], "value & text")
        self.assertEqual(finding["module"], "sfp_whois")
        self.assertEqual(unknown.status_code, 404)

    def test_status_configuration_does_not_contact_spiderfoot_server(self):
        with patch(
            "web.backend.spiderfoot_integration.http.client.HTTPConnection"
        ) as connection_factory:
            response = self.client.get("/api/intelligence/spiderfoot/status")

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["version"], "4.0.0")
        self.assertEqual(response.json()["reviewed_modules"][0]["id"], "sfp_ripe")
        connection_factory.assert_not_called()


if __name__ == "__main__":
    unittest.main()
