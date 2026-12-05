import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from location_ip_research.services.discovery_engine import DiscoveryEngine


PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIXTURE = PROJECT_ROOT / "tests" / "fixtures" / "geographic_records.csv"


class DiscoveryEngineTests(unittest.TestCase):
    def make_manifest(
        self,
        directory,
        *,
        source_path=FIXTURE,
        checksum_status="verified_by_chunked_read",
    ):
        manifest_path = Path(directory) / "manifest.json"
        manifest_path.write_text(
            json.dumps(
                {
                    "dataset_name": "Synthetic DB-IP",
                    "original_file_path": str(source_path),
                    "release_identifier": {
                        "value": "test-release",
                        "status": "inferred_from_synthetic_filename",
                    },
                    "sha256": {"value": "synthetic-checksum"},
                    "source_url": {
                        "value": "https://example.invalid/source",
                        "status": "synthetic-source",
                    },
                    "license": {"status": "synthetic-provenance-unverified"},
                    "verification_status": {
                        "sha256": checksum_status,
                    },
                }
            ),
            encoding="utf-8",
        )
        return manifest_path

    def test_streams_fixture_and_reports_metrics_by_family(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = DiscoveryEngine(FIXTURE, self.make_manifest(directory))
            result = engine.discover(0, 0, 20, search_id="fixed-search")

        self.assertEqual(result.records_examined, 8)
        self.assertEqual(result.candidate_records_found, 3)
        self.assertEqual(result.total_candidate_count, 3)
        self.assertEqual(result.returned_candidate_count, 3)
        self.assertFalse(result.candidates_truncated)
        self.assertEqual(result.ipv4_candidates, 2)
        self.assertEqual(result.ipv6_candidates, 1)
        self.assertEqual(result.skipped_missing_coordinates, 1)
        self.assertEqual(result.skipped_invalid_coordinates, 1)
        self.assertEqual(result.skipped_invalid_ip_ranges, 1)
        self.assertEqual(result.skipped_malformed_rows, 1)
        self.assertEqual(result.records_outside_radius, 1)
        self.assertEqual(result.dataset_release_identifier, "test-release")
        self.assertGreaterEqual(result.processing_duration_seconds, 0)
        self.assertEqual(result.candidates_ipv4[0].search_id, "fixed-search")
        self.assertEqual(
            result.candidates_ipv4[0].source_provenance["dataset_release_status"],
            "inferred_from_synthetic_filename",
        )
        self.assertEqual(
            result.candidates_ipv4[0].source_provenance["source_url_status"],
            "synthetic-source",
        )
        self.assertEqual(result.provenance_status, "PATH_MATCH")
        self.assertEqual(
            result.as_dict()["source_provenance"]["checksum_verification_status"],
            "verified_by_chunked_read",
        )
        self.assertEqual(
            result.candidates_ipv4[0].source_provenance[
                "checksum_verification_status"
            ],
            "verified_by_chunked_read",
        )
        self.assertFalse(result.geographic_accuracy_verified)

    def test_empty_search_result_is_valid(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = DiscoveryEngine(FIXTURE, self.make_manifest(directory))
            result = engine.discover(80, 80, 1, search_id="empty-search")
        self.assertEqual(result.candidate_records_found, 0)
        self.assertEqual(result.candidates_ipv4, ())
        self.assertEqual(result.candidates_ipv6, ())

    def test_search_coordinates_and_radius_are_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = DiscoveryEngine(FIXTURE, self.make_manifest(directory))
            with self.assertRaises(ValueError):
                engine.discover(91, 0, 1)
            with self.assertRaises(ValueError):
                engine.discover(0, 0, 501)

    def test_boolean_discovery_inputs_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = DiscoveryEngine(FIXTURE, self.make_manifest(directory))
            for latitude, longitude, radius in (
                (True, 0, 1),
                (False, 0, 1),
                (0, True, 1),
                (0, False, 1),
                (0, 0, True),
                (0, 0, False),
            ):
                with self.subTest(latitude=latitude, longitude=longitude, radius=radius):
                    with self.assertRaises(ValueError):
                        engine.discover(latitude, longitude, radius)

    def test_boolean_configured_maximum_radius_is_rejected(self):
        for maximum in (True, False):
            with self.subTest(maximum=maximum):
                with self.assertRaises(ValueError):
                    DiscoveryEngine(FIXTURE, max_radius_km=maximum)

    def test_manifest_path_match_and_mismatch_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            matching_manifest = self.make_manifest(directory, source_path=FIXTURE)
            matching = DiscoveryEngine(FIXTURE, matching_manifest).discover(80, 80, 1)

            other_dataset = Path(directory) / "other.csv"
            other_dataset.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
            mismatch_manifest = self.make_manifest(
                Path(directory),
                source_path=FIXTURE,
            )
            mismatching = DiscoveryEngine(other_dataset, mismatch_manifest).discover(
                80, 80, 1
            )

        self.assertEqual(matching.provenance_status, "PATH_MATCH")
        self.assertEqual(mismatching.provenance_status, "PATH_MISMATCH")

    def test_unavailable_manifest_and_dataset_paths_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            no_manifest = DiscoveryEngine(FIXTURE).discover(80, 80, 1)
            unavailable_dataset_path = Path(directory) / "missing.csv"
            manifest = self.make_manifest(
                directory,
                source_path=unavailable_dataset_path,
            )
            unavailable_path = DiscoveryEngine(FIXTURE, manifest).discover(80, 80, 1)

        self.assertEqual(no_manifest.provenance_status, "MANIFEST_UNAVAILABLE")
        self.assertEqual(unavailable_path.provenance_status, "PATH_UNAVAILABLE")

    def test_missing_manifest_file_is_reported_as_unavailable(self):
        with tempfile.TemporaryDirectory() as directory:
            missing_manifest = Path(directory) / "missing-manifest.json"
            result = DiscoveryEngine(FIXTURE, missing_manifest).discover(80, 80, 1)
        self.assertEqual(result.provenance_status, "MANIFEST_UNAVAILABLE")

    def test_candidate_limit_counts_all_matches_and_retains_up_to_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = DiscoveryEngine(
                FIXTURE,
                self.make_manifest(directory),
                candidate_limit=2,
            )
            result = engine.discover(0, 0, 20, search_id="limited")

        self.assertEqual(result.total_candidate_count, 3)
        self.assertEqual(result.returned_candidate_count, 2)
        self.assertTrue(result.candidates_truncated)
        self.assertEqual(result.ipv4_candidates, 2)
        self.assertEqual(result.ipv6_candidates, 1)
        self.assertEqual(len(result.candidates_ipv4), 1)
        self.assertEqual(len(result.candidates_ipv6), 1)
        self.assertEqual(result.records_examined, 8)

    def test_candidate_limit_is_validated_as_positive_integer(self):
        for limit in (True, False, 0, -1, 1.0, "2", None):
            with self.subTest(limit=limit):
                with self.assertRaises(ValueError):
                    DiscoveryEngine(FIXTURE, candidate_limit=limit)

    def test_serialized_output_separates_families_and_labels_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = DiscoveryEngine(FIXTURE, self.make_manifest(directory))
            result = engine.discover(0, 0, 20)
        serialized = result.as_dict()
        self.assertEqual(len(serialized["candidates"]["ipv4"]), 2)
        self.assertEqual(len(serialized["candidates"]["ipv6"]), 1)
        self.assertTrue(
            all(
                candidate["result_label"] == "CANDIDATE_GEOGRAPHIC_ASSOCIATION"
                for category in serialized["candidates"].values()
                for candidate in category
            )
        )
        self.assertFalse(serialized["geographic_accuracy_verified"])

    def test_limited_result_is_json_serializable_with_provenance_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            result = DiscoveryEngine(
                FIXTURE,
                self.make_manifest(directory),
                candidate_limit=2,
            ).discover(0, 0, 20)
        encoded = json.dumps(result.as_dict())
        decoded = json.loads(encoded)
        self.assertEqual(decoded["provenance_status"], "PATH_MATCH")
        self.assertEqual(
            decoded["source_provenance"]["checksum_verification_status"],
            "verified_by_chunked_read",
        )
        self.assertEqual(decoded["total_candidate_count"], 3)
        self.assertEqual(decoded["returned_candidate_count"], 2)
        self.assertTrue(decoded["candidates_truncated"])
        self.assertEqual(len(decoded["candidates"]["ipv4"]), 1)
        self.assertEqual(len(decoded["candidates"]["ipv6"]), 1)
        self.assertEqual(
            decoded["candidates"]["ipv4"][0]["source_provenance"][
                "checksum_verification_status"
            ],
            "verified_by_chunked_read",
        )


if __name__ == "__main__":
    unittest.main()
