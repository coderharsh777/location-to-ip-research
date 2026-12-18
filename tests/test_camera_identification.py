"""Pure tests for potential camera identification from Nmap metadata."""

import socket
import subprocess
import sys
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from location_ip_research.services.camera_identification import (
    classify_completed_scan,
    classify_nmap_host,
)


SCAN_TIME = "2026-12-18T04:30:00+00:00"


def host_with_port(**port_overrides):
    port = {
        "port": 554,
        "protocol": "tcp",
        "state": "open",
        "service": "rtsp",
        "product": "Hikvision DS-2CD2043G2-I IP camera RTSP server",
        "version": "5.7",
        "extra_info": None,
    }
    port.update(port_overrides)
    return {"status": "up", "addresses": [], "hostnames": [], "ports": [port]}


class CameraIdentificationTests(unittest.TestCase):
    def classify(self, host):
        return classify_nmap_host(
            host,
            target="192.0.2.10",
            scan_timestamp=SCAN_TIME,
        )

    def test_camera_service_metadata_identifies_potential_camera_and_model(self):
        result = self.classify(host_with_port())

        self.assertEqual(result["result_label"], "potential_camera")
        self.assertEqual(result["potential_manufacturer"], "Hikvision")
        self.assertEqual(result["possible_model"], "DS-2CD2043G2-I")
        self.assertEqual(result["confidence"], "high")
        self.assertIn("camera indicator", result["confidence_reasons"][0])

    def test_recorder_metadata_identifies_potential_nvr(self):
        result = self.classify(
            host_with_port(
                service="http",
                product="Dahua NVR5216-16P Network Video Recorder",
                version="4.0",
            )
        )

        self.assertEqual(result["result_label"], "potential_nvr")
        self.assertEqual(result["potential_manufacturer"], "Dahua")
        self.assertEqual(result["possible_model"], "NVR5216-16P")
        self.assertEqual(result["confidence"], "high")

    def test_http_server_banner_can_supply_weak_camera_brand_evidence(self):
        result = self.classify(
            host_with_port(
                port=80,
                service="http",
                product="Hikvision embedded web server",
                version="1.0",
            )
        )

        self.assertEqual(result["result_label"], "potential_camera")
        self.assertEqual(result["potential_manufacturer"], "Hikvision")
        self.assertEqual(result["confidence"], "low")

    def test_ordinary_web_server_is_not_labeled_as_a_potential_camera(self):
        result = self.classify(
            host_with_port(
                port=80,
                service="http",
                product="Apache httpd",
                version="2.4.62",
            )
        )

        self.assertEqual(result["result_label"], "not_camera")
        self.assertEqual(result["confidence"], "low")

    def test_missing_service_evidence_and_missing_banners_are_insufficient(self):
        no_ports = self.classify({"status": "up", "ports": []})
        no_banners = self.classify(
            host_with_port(
                service="http",
                product=None,
                version=None,
                extra_info=None,
            )
        )

        self.assertEqual(no_ports["result_label"], "insufficient_evidence")
        self.assertEqual(no_banners["result_label"], "insufficient_evidence")
        self.assertEqual(no_banners["detected_services"][0]["service"], "http")

    def test_classifier_does_not_authenticate_request_streams_or_start_scans(self):
        with (
            patch("subprocess.run") as run,
            patch("socket.create_connection") as create_connection,
            patch("socket.socket.connect") as socket_connect,
            patch("urllib.request.urlopen") as urlopen,
        ):
            result = self.classify(host_with_port())

        run.assert_not_called()
        create_connection.assert_not_called()
        socket_connect.assert_not_called()
        urlopen.assert_not_called()
        self.assertTrue(
            any("No authentication" in item for item in result["limitations"])
        )
        self.assertNotIn("confirmed_camera", result["result_label"])

    def test_completed_scan_classifier_preserves_scan_timestamp(self):
        result = classify_completed_scan(
            [host_with_port()],
            target="192.0.2.10",
            scan_timestamp=SCAN_TIME,
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["scan_timestamp"], SCAN_TIME)
        self.assertEqual(result[0]["ip_address"], "192.0.2.10")
        self.assertEqual(
            result[0]["geographic_association"]["status"],
            "unresolved",
        )
        self.assertEqual(result[0]["camera_location"]["status"], "not_established")
        self.assertEqual(result[0]["camera_location"]["latitude"], None)
        self.assertEqual(result[0]["ip_classification"]["authorization_to_scan"], "not_assessed")


if __name__ == "__main__":
    unittest.main()
