import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from location_ip_research.models.normalized_evidence import normalize_evidence
from location_ip_research.services.adapter_errors import (
    AdapterDisabledError,
    AuthorizationRequiredError,
    InvalidTargetError,
    ToolUnavailableError,
    UnauthorizedTargetError,
)
from location_ip_research.services.nmap_adapter import NmapAdapter
from location_ip_research.services.spiderfoot_adapter import SpiderFootAdapter


class NormalizedEvidenceTests(unittest.TestCase):
    def base_record(self):
        return {
            "evidence_id": "ev-1",
            "source_tool": "nmap",
            "target": "192.0.2.10",
            "evidence_type": "observed_services",
            "observed_value": {"port": 443},
            "observed_at": "2026-01-02T00:00:00Z",
            "confidence": 0.9,
            "authorization_scope": "approved lab host",
            "collection_status": "collected",
        }

    def test_normalizes_timestamp_source_names_and_structured_value(self):
        evidence = normalize_evidence(
            {
                "evidence_id": " ev-1 ",
                "source_tool": "NMAP",
                "target": " 192.0.2.10 ",
                "evidence_type": "OBSERVED_SERVICES",
                "observed_value": {"service": "https", "port": 443},
                "observed_at": "2026-01-02T03:04:05+03:00",
                "confidence": 0.9,
                "authorization_scope": "approved lab host",
                "collection_status": "COLLECTED",
            }
        )

        self.assertEqual(evidence.source_tool, "nmap")
        self.assertEqual(evidence.evidence_type, "observed_services")
        self.assertEqual(evidence.observed_value, '{"port":443,"service":"https"}')
        self.assertEqual(
            evidence.observed_at,
            datetime(2026, 1, 2, 0, 4, 5, tzinfo=timezone.utc),
        )
        self.assertEqual(evidence.as_dict()["observed_at"], "2026-01-02T00:04:05Z")
        json.dumps(evidence.as_dict())

    def test_keeps_geographic_association_distinct_from_physical_location(self):
        evidence = normalize_evidence(
            {
                "evidence_id": "geo-1",
                "source_tool": "DB-IP",
                "target": "198.51.100.10",
                "evidence_type": "geographic_association",
                "observed_value": {"country": "PK"},
                "observed_at": "2026-01-02T00:00:00Z",
                "confidence": None,
                "authorization_scope": None,
                "collection_status": "collected",
            }
        )

        self.assertEqual(evidence.evidence_type, "geographic_association")
        self.assertEqual(evidence.source_tool, "db-ip")
        self.assertIsNone(evidence.confidence)

    def test_rejects_mismatched_evidence_source_and_invalid_confidence(self):
        base = self.base_record()
        base["evidence_type"] = "routing_information"
        base["confidence"] = 0.9
        with self.assertRaises(ValueError):
            normalize_evidence(base)

        base["evidence_type"] = "observed_services"
        base["confidence"] = 1.1
        with self.assertRaises(ValueError):
            normalize_evidence(base)

    def test_rejects_missing_fields_and_invalid_metadata(self):
        for field in self.base_record():
            record = self.base_record()
            del record[field]
            with self.subTest(missing_field=field), self.assertRaises(ValueError):
                normalize_evidence(record)

        invalid_records = (
            ("source_tool", "unknown"),
            ("evidence_type", "physical_location"),
            ("collection_status", "pending"),
            ("authorization_scope", 42),
            ("observed_at", "2026-01-02T00:00:00"),
            ("observed_at", "not-a-timestamp"),
            ("confidence", True),
            ("confidence", float("nan")),
            ("confidence", float("inf")),
            ("confidence", -0.1),
            ("confidence", 1.1),
            ("confidence", "0.9"),
        )
        for field, value in invalid_records:
            record = self.base_record()
            record[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(
                (TypeError, ValueError)
            ):
                normalize_evidence(record)

    def test_rejects_non_json_and_non_finite_observed_values(self):
        for observed_value in (object(), {"score": float("nan")}):
            record = self.base_record()
            record["observed_value"] = observed_value
            with self.subTest(observed_value=observed_value), self.assertRaises(
                ValueError
            ):
                normalize_evidence(record)

    def test_accepts_each_supported_source_evidence_and_status_combination(self):
        source_evidence_types = {
            "db-ip": ("geographic_association",),
            "nmap": ("observed_services",),
            "spiderfoot": (
                "registration_information",
                "routing_information",
                "osint_finding",
            ),
        }
        for source, evidence_types in source_evidence_types.items():
            for evidence_type in evidence_types:
                for status in ("not_collected", "collected", "blocked", "failed"):
                    record = self.base_record()
                    record.update(
                        source_tool=source,
                        evidence_type=evidence_type,
                        collection_status=status,
                    )
                    with self.subTest(
                        source=source, evidence_type=evidence_type, status=status
                    ):
                        self.assertEqual(
                            normalize_evidence(record).collection_status, status
                        )


class NmapAdapterTests(unittest.TestCase):
    def make_executable(self, directory):
        executable = Path(directory) / "nmap.exe"
        executable.write_bytes(b"test placeholder; never executed")
        return executable

    def test_missing_nmap_executable_is_unavailable(self):
        adapter = NmapAdapter(executable=Path("missing-nmap.exe"))
        self.assertFalse(adapter.is_available())

    def test_discovers_executable_from_environment_and_rejects_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = self.make_executable(directory)
            with patch.dict(os.environ, {"NMAP_EXECUTABLE": str(executable)}):
                adapter = NmapAdapter()
            self.assertEqual(adapter.executable_path, executable.resolve())
            self.assertTrue(adapter.is_available())

            adapter = NmapAdapter(executable=directory)
            self.assertFalse(adapter.is_available())

    def test_rejects_string_allowlist_and_invalid_or_noncanonical_targets(self):
        with self.assertRaises(TypeError):
            NmapAdapter(allowed_targets="192.0.2.10")

        with tempfile.TemporaryDirectory() as directory:
            adapter = NmapAdapter(
                enabled=True,
                executable=self.make_executable(directory),
                allowed_targets=("2001:DB8::10",),
            )
            self.assertEqual(
                adapter.authorize_target(
                    "2001:db8:0:0:0:0:0:10",
                    authorization_scope="approved IPv6 lab host",
                ),
                "2001:db8::10",
            )
            for target in ("0.0.0.0", "::", "ff02::1"):
                with self.subTest(target=target), self.assertRaises(InvalidTargetError):
                    adapter.authorize_target(
                        target, authorization_scope="approved lab host"
                    )

    def test_rejects_blank_or_non_string_authorization_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            adapter = NmapAdapter(
                enabled=True,
                executable=self.make_executable(directory),
                allowed_targets=("192.0.2.10",),
            )
            for scope in (" ", 42):
                with self.subTest(scope=scope), self.assertRaises(
                    AuthorizationRequiredError
                ):
                    adapter.authorize_target("192.0.2.10", authorization_scope=scope)

    def test_adapter_is_disabled_by_default(self):
        with tempfile.TemporaryDirectory() as directory:
            adapter = NmapAdapter(
                executable=self.make_executable(directory),
                allowed_targets=("192.0.2.10",),
            )
            self.assertFalse(adapter.enabled)
            with self.assertRaises(AdapterDisabledError):
                adapter.authorize_target(
                    "192.0.2.10", authorization_scope="approved lab host"
                )

    def test_requires_scope_and_exact_single_target_allowlist(self):
        with tempfile.TemporaryDirectory() as directory:
            adapter = NmapAdapter(
                enabled=True,
                executable=self.make_executable(directory),
                allowed_targets=("192.0.2.10", "2001:db8::10"),
            )
            with self.assertRaises(AuthorizationRequiredError):
                adapter.authorize_target("192.0.2.10", authorization_scope=None)
            with self.assertRaises(UnauthorizedTargetError):
                adapter.authorize_target(
                    "192.0.2.11", authorization_scope="approved lab host"
                )
            self.assertEqual(
                adapter.authorize_target(
                    "2001:db8::10", authorization_scope="approved IPv6 lab host"
                ),
                "2001:db8::10",
            )

    def test_rejects_invalid_ranges_and_non_address_targets(self):
        with tempfile.TemporaryDirectory() as directory:
            adapter = NmapAdapter(
                enabled=True,
                executable=self.make_executable(directory),
                allowed_targets=("192.0.2.10",),
            )
            for target in (
                "192.0.2.0/24",
                "example.com",
                "not-an-ip",
                "255.255.255.255",
            ):
                with self.subTest(target=target):
                    with self.assertRaises(InvalidTargetError):
                        adapter.authorize_target(
                            target, authorization_scope="approved lab host"
                        )

    def test_explicitly_allowlisted_loopback_is_valid_for_local_testing(self):
        with tempfile.TemporaryDirectory() as directory:
            adapter = NmapAdapter(
                enabled=True,
                executable=self.make_executable(directory),
                allowed_targets=("127.0.0.1",),
            )
            self.assertEqual(
                adapter.authorize_target(
                    "127.0.0.1", authorization_scope="approved local test host"
                ),
                "127.0.0.1",
            )

    def test_enabled_adapter_reports_missing_executable_explicitly(self):
        adapter = NmapAdapter(
            enabled=True,
            executable=Path("missing-nmap.exe"),
            allowed_targets=("192.0.2.10",),
        )
        with self.assertRaises(ToolUnavailableError):
            adapter.authorize_target(
                "192.0.2.10", authorization_scope="approved lab host"
            )


class SpiderFootAdapterTests(unittest.TestCase):
    def test_missing_installation_is_unavailable(self):
        adapter = SpiderFootAdapter(installation_path=Path("missing-spiderfoot"))
        self.assertFalse(adapter.is_available())
        with self.assertRaises(AdapterDisabledError):
            adapter.assert_ready()

    def test_enabled_adapter_requires_installation_but_does_not_run_it(self):
        with tempfile.TemporaryDirectory() as directory:
            adapter = SpiderFootAdapter(enabled=True, installation_path=directory)
            with self.assertRaises(ToolUnavailableError):
                adapter.assert_ready()

            Path(directory, "sf.py").write_text(
                "raise SystemExit('must not execute')\n", encoding="utf-8"
            )
            self.assertTrue(adapter.is_available())
            self.assertIsNone(adapter.assert_ready())

    def test_non_passive_policy_is_rejected(self):
        with self.assertRaises(ValueError):
            SpiderFootAdapter(passive_only=False)

    def test_discovers_installation_from_environment_and_requires_boolean_policy(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "sf.py").write_text("", encoding="utf-8")
            with patch.dict(os.environ, {"SPIDERFOOT_HOME": directory}):
                adapter = SpiderFootAdapter(enabled=True)
            self.assertEqual(adapter.installation_path, Path(directory))
            self.assertTrue(adapter.is_available())
            self.assertIsNone(adapter.assert_ready())
            self.assertTrue(adapter.passive_only)

        for policy in (False, None, "passive"):
            with self.subTest(policy=policy), self.assertRaises(ValueError):
                SpiderFootAdapter(passive_only=policy)

    def test_readiness_check_does_not_launch_processes_or_network_connections(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "sf.py").write_text("", encoding="utf-8")
            adapter = SpiderFootAdapter(enabled=True, installation_path=directory)
            with (
                patch("subprocess.Popen") as popen,
                patch("subprocess.run") as run,
                patch("socket.create_connection") as create_connection,
                patch("socket.socket.connect") as socket_connect,
            ):
                self.assertIsNone(adapter.assert_ready())
            popen.assert_not_called()
            run.assert_not_called()
            create_connection.assert_not_called()
            socket_connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
