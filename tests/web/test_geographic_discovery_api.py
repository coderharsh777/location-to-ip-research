"""HTTP tests for the local geographic discovery API."""

import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from web.backend.app import app
from web.backend.services import get_discovery_engine
from location_ip_research.services.discovery_engine import DiscoveryEngine

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = PROJECT_ROOT / "tests" / "fixtures" / "geographic_records.csv"


class GeographicDiscoveryApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.manifest_path = Path(self.temporary_directory.name) / "manifest.json"
        self._write_manifest(FIXTURE_PATH)
        self.engine = DiscoveryEngine(
            dataset_path=FIXTURE_PATH,
            manifest_path=self.manifest_path,
            candidate_limit=2,
        )
        self._use_engine(self.engine)
        self.client = TestClient(app, raise_server_exceptions=False)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        self.temporary_directory.cleanup()

    def _write_manifest(self, dataset_path: Path) -> None:
        self.manifest_path.write_text(
            json.dumps(
                {
                    "dataset_name": "Synthetic DB-IP",
                    "original_file_path": str(dataset_path),
                    "release_identifier": {
                        "value": "test-release",
                        "status": "inferred_from_synthetic_filename",
                    },
                    "sha256": {
                        "value": "synthetic-checksum",
                        "status": "synthetic-verification",
                    },
                    "source_url": {
                        "value": "https://example.invalid/synthetic-source",
                        "status": "synthetic-source",
                    },
                    "license": {
                        "status": "synthetic-license",
                        "attribution_status": "synthetic-attribution",
                    },
                    "verification_status": {
                        "dataset_release_and_source": "synthetic-verification",
                        "sha256": "synthetic-verification",
                    },
                }
            ),
            encoding="utf-8",
        )

    def _use_engine(self, engine: DiscoveryEngine) -> None:
        app.dependency_overrides[get_discovery_engine] = lambda: engine

    def test_health_reports_process_status_only(self) -> None:
        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        self.assertNotIn("dataset", response.json())

    def test_discovery_preserves_families_truncation_and_provenance(self) -> None:
        response = self.client.post(
            "/api/geographic-discovery",
            json={"latitude": 0, "longitude": 0, "radius_km": 20},
        )

        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result["records_examined"], 8)
        self.assertEqual(result["candidate_records_found"], 3)
        self.assertEqual(result["ipv4_candidates"], 2)
        self.assertEqual(result["ipv6_candidates"], 1)
        self.assertEqual(result["total_candidate_count"], 3)
        self.assertEqual(result["returned_candidate_count"], 2)
        self.assertTrue(result["candidates_truncated"])
        self.assertEqual(result["skipped_missing_coordinates"], 1)
        self.assertEqual(result["skipped_invalid_coordinates"], 1)
        self.assertEqual(result["skipped_invalid_ip_ranges"], 1)
        self.assertEqual(result["skipped_malformed_rows"], 1)
        self.assertEqual(result["records_outside_radius"], 1)
        self.assertEqual(len(result["candidates"]["ipv4"]), 1)
        self.assertEqual(len(result["candidates"]["ipv6"]), 1)
        self.assertNotIn("candidate_limit", result)
        self.assertEqual(
            result["candidates"]["ipv4"][0]["result_label"],
            "CANDIDATE_GEOGRAPHIC_ASSOCIATION",
        )
        self.assertEqual(result["provenance_status"], "PATH_MATCH")
        self.assertEqual(
            result["source_provenance"]["sha256"],
            "synthetic-checksum",
        )
        self.assertFalse(result["geographic_accuracy_verified"])
        self.assertGreaterEqual(result["processing_duration_seconds"], 0)

    def test_invalid_latitude_and_longitude_are_rejected(self) -> None:
        for field, value in (("latitude", 91), ("longitude", -181)):
            with self.subTest(field=field):
                request = {"latitude": 0, "longitude": 0, "radius_km": 5}
                request[field] = value
                response = self.client.post(
                    "/api/geographic-discovery",
                    json=request,
                )
                self.assertEqual(response.status_code, 422)

    def test_zero_negative_and_excessive_radius_are_rejected(self) -> None:
        for radius in (0, -1, 500.1):
            with self.subTest(radius=radius):
                response = self.client.post(
                    "/api/geographic-discovery",
                    json={"latitude": 0, "longitude": 0, "radius_km": radius},
                )
                self.assertEqual(response.status_code, 422)

    def test_boolean_coordinate_and_radius_values_are_rejected(self) -> None:
        requests = (
            {"latitude": True, "longitude": 0, "radius_km": 5},
            {"latitude": 0, "longitude": False, "radius_km": 5},
            {"latitude": 0, "longitude": 0, "radius_km": True},
        )
        for request in requests:
            with self.subTest(request=request):
                response = self.client.post(
                    "/api/geographic-discovery",
                    json=request,
                )
                self.assertEqual(response.status_code, 422)

    def test_missing_and_malformed_fields_are_rejected(self) -> None:
        missing_field = self.client.post(
            "/api/geographic-discovery",
            json={"latitude": 0, "longitude": 0},
        )
        malformed_field = self.client.post(
            "/api/geographic-discovery",
            json={"latitude": "0", "longitude": 0, "radius_km": 5},
        )
        user_candidate_limit = self.client.post(
            "/api/geographic-discovery",
            json={
                "latitude": 0,
                "longitude": 0,
                "radius_km": 5,
                "candidate_limit": 1,
            },
        )

        self.assertEqual(missing_field.status_code, 422)
        self.assertEqual(malformed_field.status_code, 422)
        self.assertEqual(user_candidate_limit.status_code, 422)

    def test_non_finite_radius_is_rejected_by_engine_validator(self) -> None:
        response = self.client.post(
            "/api/geographic-discovery",
            content=b'{"latitude":0,"longitude":0,"radius_km":1e309}',
            headers={"content-type": "application/json"},
        )

        self.assertEqual(response.status_code, 422)

    def test_missing_dataset_returns_service_unavailable(self) -> None:
        missing_dataset = Path(self.temporary_directory.name) / "missing.csv"
        missing_engine = DiscoveryEngine(
            dataset_path=missing_dataset,
            manifest_path=self.manifest_path,
        )
        self._use_engine(missing_engine)

        response = self.client.post(
            "/api/geographic-discovery",
            json={"latitude": 0, "longitude": 0, "radius_km": 5},
        )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"],
            "The configured discovery dataset is unavailable.",
        )
        self.assertNotIn(self.temporary_directory.name, response.text)

    def test_missing_manifest_status_is_preserved(self) -> None:
        missing_manifest_engine = DiscoveryEngine(
            dataset_path=FIXTURE_PATH,
            manifest_path=Path(self.temporary_directory.name) / "missing.json",
            candidate_limit=2,
        )
        self._use_engine(missing_manifest_engine)

        response = self.client.post(
            "/api/geographic-discovery",
            json={"latitude": 0, "longitude": 0, "radius_km": 20},
        )

        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result["provenance_status"], "MANIFEST_UNAVAILABLE")
        self.assertEqual(
            result["source_provenance"]["provenance_status"],
            "MANIFEST_UNAVAILABLE",
        )

    def test_unexpected_discovery_error_returns_safe_server_error(self) -> None:
        class FailingEngine:
            def discover(self, *args, **kwargs):
                raise RuntimeError("internal detail: local path")

        app.dependency_overrides[get_discovery_engine] = lambda: FailingEngine()
        with self.assertLogs("web.backend.app", level="ERROR"):
            response = self.client.post(
                "/api/geographic-discovery",
                json={"latitude": 0, "longitude": 0, "radius_km": 5},
            )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json()["detail"],
            "Geographic discovery could not be completed.",
        )
        self.assertNotIn("internal detail", response.text)


if __name__ == "__main__":
    unittest.main()
