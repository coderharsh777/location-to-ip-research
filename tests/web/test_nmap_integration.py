"""Mocked tests for the manually initiated Nmap HTTP integration."""

import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from web.backend.app import app
from web.backend.services import get_worldwide_index
from location_ip_research.services.spatial_index import SpatialIndex


NMAP_XML = """<?xml version="1.0"?>
<nmaprun>
  <host>
    <status state="up" />
    <address addr="127.0.0.1" addrtype="ipv4" />
    <hostnames><hostname name="localhost" type="PTR" /></hostnames>
    <ports>
      <port protocol="tcp" portid="8080">
        <state state="open" />
        <service name="http" product="Example Server" version="1.2" />
      </port>
      <port protocol="tcp" portid="554">
        <state state="open" />
        <service name="rtsp" product="Hikvision DS-2CD2043G2-I IP camera"
          version="5.7" extrainfo="RTSP server" tunnel="ssl" devicetype="webcam"
          method="probed" conf="10" />
      </port>
    </ports>
  </host>
</nmaprun>
"""


class NmapIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        fixture = Path(__file__).resolve().parents[1] / "fixtures" / "geographic_records.csv"
        self.dataset = self.root / "geographic_records.csv"
        self.dataset.write_text(
            fixture.read_text(encoding="utf-8")
            + "127.0.0.1,127.0.0.1,NA,US,Test Region,Authorized Test Host,12.34,56.78\n",
            encoding="utf-8",
        )
        self.manifest = self.root / "manifest.json"
        self.manifest.write_text(
            json.dumps({"sha256": {"value": hashlib.sha256(self.dataset.read_bytes()).hexdigest()}}),
            encoding="utf-8",
        )
        self.index = SpatialIndex(
            self.root / "worldwide.sqlite3",
            self.dataset,
            self.manifest,
        )
        self.index.build()
        app.dependency_overrides[get_worldwide_index] = lambda: self.index
        self.client = TestClient(app)
        self.executable = self.root / "nmap.exe"
        self.executable.write_bytes(b"test placeholder; mocked and never executed")
        self.environment = patch.dict(
            os.environ,
            {
                "NMAP_ENABLED": "true",
                "NMAP_EXECUTABLE": str(self.executable),
                "NMAP_ALLOWED_TARGETS": "127.0.0.1",
            },
        )
        self.environment.start()

    def tearDown(self):
        self.environment.stop()
        app.dependency_overrides.pop(get_worldwide_index, None)
        self.directory.cleanup()

    def payload(self, **overrides):
        request = {
            "target": "127.0.0.1",
            "authorization_scope": "approved local test host",
            "authorization_confirmed": True,
        }
        request.update(overrides)
        return request

    def target_review_payload(self, **overrides):
        request = {
            "candidate_ip_start": "127.0.0.0",
            "candidate_ip_end": "127.0.0.1",
            "target": "127.0.0.1",
            "authorization_scope": "approved local test host",
            "authorization_confirmed": True,
        }
        request.update(overrides)
        return request

    def test_target_review_checks_exact_allowlist_without_executing_nmap(self):
        with patch("web.backend.nmap_integration.subprocess.run") as run:
            response = self.client.post(
                "/api/intelligence/nmap/target-review",
                json=self.target_review_payload(),
            )

        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result["target"], "127.0.0.1")
        self.assertEqual(result["candidate_ip_start"], "127.0.0.0")
        self.assertEqual(result["candidate_ip_end"], "127.0.0.1")
        self.assertEqual(result["allowlist_status"], "exact_ip_allowlisted")
        self.assertEqual(
            result["authorization_status"],
            "user_attested_not_independently_verified",
        )
        self.assertEqual(result["ip_classification"]["classification"], "loopback")
        self.assertTrue(result["nmap_enabled"])
        self.assertTrue(result["nmap_available"])
        self.assertTrue(result["scan_can_be_started"])
        self.assertEqual(
            result["scan_status"],
            "ready_for_separate_manual_initiation",
        )
        self.assertFalse(result["scan_performed"])
        run.assert_not_called()

    def test_target_review_supports_exact_ipv6_allowlist_entries(self):
        with patch.dict(os.environ, {"NMAP_ALLOWED_TARGETS": "2001:db8::10"}):
            with patch("web.backend.nmap_integration.subprocess.run") as run:
                response = self.client.post(
                    "/api/intelligence/nmap/target-review",
                    json=self.target_review_payload(
                        candidate_ip_start="2001:db8::",
                        candidate_ip_end="2001:db8::ffff",
                        target="2001:db8::10",
                    ),
                )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["address_family"], 6)
        self.assertEqual(response.json()["target"], "2001:db8::10")
        self.assertEqual(
            response.json()["ip_classification"]["classification"],
            "special_purpose",
        )
        self.assertFalse(response.json()["scan_performed"])
        run.assert_not_called()

    def test_target_review_rejects_unallowlisted_cidr_out_of_range_and_unconfirmed(self):
        with patch("web.backend.nmap_integration.subprocess.run") as run:
            unallowlisted = self.client.post(
                "/api/intelligence/nmap/target-review",
                json=self.target_review_payload(target="192.0.2.10"),
            )
            cidr = self.client.post(
                "/api/intelligence/nmap/target-review",
                json=self.target_review_payload(target="127.0.0.1/32"),
            )
            outside_candidate = self.client.post(
                "/api/intelligence/nmap/target-review",
                json=self.target_review_payload(
                    candidate_ip_start="192.0.2.0",
                    candidate_ip_end="192.0.2.255",
                ),
            )
            unconfirmed = self.client.post(
                "/api/intelligence/nmap/target-review",
                json=self.target_review_payload(authorization_confirmed=False),
            )

        self.assertEqual(unallowlisted.status_code, 403)
        self.assertEqual(cidr.status_code, 422)
        self.assertEqual(outside_candidate.status_code, 403)
        self.assertEqual(unconfirmed.status_code, 403)
        run.assert_not_called()

    def test_explicit_scan_returns_parsed_xml_without_shell_execution(self):
        completed = subprocess.CompletedProcess(
            args=["nmap"], returncode=0, stdout=NMAP_XML, stderr=""
        )
        with patch(
            "web.backend.nmap_integration.subprocess.run",
            return_value=completed,
        ) as run:
            response = self.client.post(
                "/api/intelligence/nmap/scans",
                json=self.payload(),
            )

        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["hosts"][0]["addresses"][0]["address"], "127.0.0.1")
        self.assertEqual(result["hosts"][0]["ports"][0]["port"], 8080)
        self.assertEqual(result["hosts"][0]["ports"][0]["service"], "http")
        self.assertEqual(result["hosts"][0]["ports"][0]["version"], "1.2")
        self.assertEqual(
            result["hosts"][0]["ports"][1]["device_type"],
            "webcam",
        )
        self.assertEqual(
            result["hosts"][0]["ports"][1]["service_confidence"],
            "10",
        )
        camera = result["camera_identifications"][0]
        self.assertEqual(camera["result_label"], "potential_camera")
        self.assertEqual(camera["potential_manufacturer"], "Hikvision")
        self.assertEqual(camera["scan_timestamp"], result["completed_at"])
        self.assertEqual(camera["geographic_association"]["status"], "resolved")
        self.assertEqual(camera["geographic_association"]["city"], "Authorized Test Host")
        self.assertEqual(camera["geographic_association"]["latitude"], 12.34)
        self.assertEqual(camera["camera_location"]["status"], "not_established")
        self.assertIsNone(camera["camera_location"]["latitude"])
        self.assertEqual(camera["ip_classification"]["classification"], "loopback")
        self.assertEqual(run.call_count, 1)
        command = run.call_args.args[0]
        self.assertEqual(command[-1], "127.0.0.1")
        self.assertIn("--top-ports", command)
        self.assertIn("20", command)
        self.assertIn("--version-light", command)
        self.assertNotIn("-A", command)
        self.assertNotIn("-sC", command)
        self.assertNotIn("-O", command)
        self.assertFalse(any(argument.startswith("--script") for argument in command))
        self.assertIs(run.call_args.kwargs["shell"], False)

    def test_requires_explicit_confirmation_and_allowlisted_single_ip(self):
        with patch("web.backend.nmap_integration.subprocess.run") as run:
            no_confirmation = self.client.post(
                "/api/intelligence/nmap/scans",
                json=self.payload(authorization_confirmed=False),
            )
            unlisted = self.client.post(
                "/api/intelligence/nmap/scans",
                json=self.payload(target="192.0.2.10"),
            )
            range_target = self.client.post(
                "/api/intelligence/nmap/scans",
                json=self.payload(target="192.0.2.0/24"),
            )

        self.assertEqual(no_confirmation.status_code, 403)
        self.assertEqual(unlisted.status_code, 403)
        self.assertEqual(range_target.status_code, 422)
        run.assert_not_called()

    def test_reports_disabled_or_timed_out_execution(self):
        with patch.dict(os.environ, {"NMAP_ENABLED": "false"}):
            status = self.client.get("/api/intelligence/nmap/status")
            with patch("web.backend.nmap_integration.subprocess.run") as run:
                review = self.client.post(
                    "/api/intelligence/nmap/target-review",
                    json=self.target_review_payload(),
                )
            disabled = self.client.post(
                "/api/intelligence/nmap/scans",
                json=self.payload(),
            )
        self.assertEqual(status.status_code, 200)
        self.assertFalse(status.json()["enabled"])
        self.assertEqual(review.status_code, 200, review.text)
        self.assertFalse(review.json()["nmap_enabled"])
        self.assertFalse(review.json()["scan_can_be_started"])
        self.assertEqual(review.json()["scan_status"], "nmap_disabled")
        self.assertFalse(review.json()["scan_performed"])
        run.assert_not_called()
        self.assertEqual(disabled.status_code, 503)

        with patch(
            "web.backend.nmap_integration.subprocess.run",
            side_effect=subprocess.TimeoutExpired("nmap", 130),
        ):
            timed_out = self.client.post(
                "/api/intelligence/nmap/scans",
                json=self.payload(),
            )
        self.assertEqual(timed_out.status_code, 504)

    def test_status_check_is_local_and_does_not_execute_nmap(self):
        with patch("web.backend.nmap_integration.subprocess.run") as run:
            response = self.client.get("/api/intelligence/nmap/status")

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["allowed_targets"], ["127.0.0.1"])
        self.assertTrue(response.json()["available"])
        run.assert_not_called()

    def test_dashboard_exposes_explicit_tool_forms(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        for element_id in (
            "intelligence-toggle",
            "nmap-form",
            "nmap-target",
            "nmap-authorization-confirmed",
            "candidate-review-target",
            "authorized-target-review-panel",
            "authorized-target-ip",
            "authorized-target-scope",
            "authorized-target-confirmed",
            "authorized-target-review-submit",
            "authorized-target-open-nmap",
            "camera-identification-results",
            "camera-export-csv",
            "spiderfoot-form",
            "spiderfoot-target",
            "spiderfoot-ripe",
            "spiderfoot-whois",
        ):
            self.assertIn(f'id="{element_id}"', response.text)
        self.assertIn("does not establish physical camera location", response.text)
        self.assertIn("No authentication, video-stream, snapshot", response.text)
        self.assertIn("Review checks that the IP is inside the selected DB-IP range", response.text)
        self.assertIn("it performs no scan or device request", response.text)


if __name__ == "__main__":
    unittest.main()
