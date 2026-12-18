"""Route tests for the local browser dashboard and its static assets."""

import tempfile
import unittest
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from web.backend.app import app
from web.backend.services import get_discovery_engine, get_worldwide_index
from location_ip_research.services.discovery_engine import DiscoveryEngine
from location_ip_research.services.spatial_index import SpatialIndex

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = PROJECT_ROOT / "tests" / "fixtures" / "geographic_records.csv"


class DashboardRouteTests(unittest.TestCase):
    def setUp(self) -> None:
        app.dependency_overrides.clear()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    def test_manifest_distinguishes_teacher_handoff_from_original_source(self) -> None:
        manifest = json.loads(
            (PROJECT_ROOT / "dataset_manifest.json").read_text(encoding="utf-8")
        )

        self.assertEqual(
            manifest["local_file_provenance"]["status"],
            "SUPPLIED_BY_TEACHER",
        )
        self.assertEqual(
            manifest["local_file_provenance"]["original_download_history"],
            "unverified",
        )
        self.assertEqual(manifest["original_publisher"]["value"], "DB-IP")
        self.assertEqual(
            manifest["original_publisher"]["status"],
            "identified_from_dataset_information_original_download_history_unverified",
        )
        self.assertEqual(manifest["release_identifier"]["value"], "2026-10")
        self.assertEqual(
            manifest["release_identifier"]["status"],
            "inferred_from_local_filename",
        )
        self.assertEqual(
            manifest["sha256"]["value"],
            "28f4b1e7ddcf8d88768383d6b3140b4eac726b27448d1eb94a99a97637352711",
        )
        self.assertEqual(
            manifest["sha256"]["status"],
            "verified_by_chunked_read_against_recorded_baseline",
        )

    def test_root_serves_dashboard_html(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers["content-type"].startswith("text/html"))
        self.assertIn("GEO/INTEL", response.text)
        self.assertIn('href="/static/styles.css"', response.text)
        self.assertIn('href="/static/vendor/leaflet/leaflet.css"', response.text)
        self.assertIn('src="/static/vendor/leaflet/leaflet.js"', response.text)
        self.assertIn('src="/static/csv-export.js"', response.text)
        self.assertIn('src="/static/candidate-management.js"', response.text)
        self.assertIn('src="/static/map-view.js"', response.text)
        self.assertIn('src="/static/app.js"', response.text)
        self.assertIn('id="discovery-map"', response.text)
        self.assertIn('id="geographic-discovery"', response.text)
        self.assertIn('id="search-toggle"', response.text)
        self.assertIn('id="mode-selector"', response.text)
        self.assertIn('id="worldwide-filter-panel"', response.text)
        self.assertIn('id="worldwide-country-filter"', response.text)
        self.assertIn('id="candidate-management-panel"', response.text)
        self.assertIn('id="candidate-country-filter"', response.text)
        self.assertIn('id="candidate-classification-filter"', response.text)
        self.assertIn('id="candidate-export-csv"', response.text)
        self.assertIn("it never starts scans", response.text)
        self.assertIn(
            'data-mode="worldwide" role="tab" aria-selected="true">WORLDWIDE',
            response.text,
        )
        self.assertIn(
            '<footer class="data-attribution" aria-label="Dataset attribution">',
            response.text,
        )
        self.assertIn(
            '<a href="https://db-ip.com" rel="noopener noreferrer">IP Geolocation by DB-IP</a>',
            response.text,
        )
        self.assertNotIn('class="sidebar"', response.text)
        self.assertNotIn('src="https://', response.text)

    def test_static_stylesheet_and_script_are_served(self) -> None:
        stylesheet = self.client.get("/static/styles.css")
        leaflet_stylesheet = self.client.get("/static/vendor/leaflet/leaflet.css")
        leaflet_script = self.client.get("/static/vendor/leaflet/leaflet.js")
        leaflet_license = self.client.get("/static/vendor/leaflet/LICENSE")
        map_view = self.client.get("/static/map-view.js")
        csv_export = self.client.get("/static/csv-export.js")
        candidate_management = self.client.get("/static/candidate-management.js")
        script = self.client.get("/static/app.js")

        self.assertEqual(stylesheet.status_code, 200)
        self.assertTrue(stylesheet.headers["content-type"].startswith("text/css"))
        self.assertIn("color-scheme: dark", stylesheet.text)
        self.assertIn("position: fixed !important", stylesheet.text)
        self.assertIn("inset: 0", stylesheet.text)
        self.assertIn(".data-attribution {", stylesheet.text)
        self.assertIn(".map-filter-panel {", stylesheet.text)
        self.assertIn("display: inline-flex;", stylesheet.text)
        self.assertIn("left: 84px;", stylesheet.text)
        mobile_styles = stylesheet.text.split("@media (max-width: 760px)", 1)[1]
        self.assertIn(".data-attribution {", mobile_styles)
        self.assertIn("body.details-open .data-attribution {", mobile_styles)
        self.assertEqual(leaflet_stylesheet.status_code, 200)
        self.assertTrue(leaflet_stylesheet.headers["content-type"].startswith("text/css"))
        self.assertIn("leaflet-control-zoom", leaflet_stylesheet.text)
        self.assertEqual(leaflet_script.status_code, 200)
        self.assertTrue(
            leaflet_script.headers["content-type"].startswith(("text/javascript", "application/javascript"))
        )
        self.assertIn("Leaflet 1.9.4", leaflet_script.text)
        self.assertEqual(leaflet_license.status_code, 200)
        self.assertIn("BSD 2-Clause License", leaflet_license.text)
        self.assertEqual(map_view.status_code, 200)
        self.assertIn("collectCandidateMarkers", map_view.text)
        self.assertIn("mapConfig.satelliteEnabled", map_view.text)
        self.assertIn("mapConfig.tileAttribution", map_view.text)
        self.assertNotIn("https://", map_view.text)
        for image in (
            "images/layers.png",
            "images/layers-2x.png",
            "images/marker-icon.png",
            "images/marker-icon-2x.png",
            "images/marker-shadow.png",
        ):
            asset = self.client.get(f"/static/vendor/leaflet/{image}")
            self.assertEqual(asset.status_code, 200, image)

        self.assertEqual(csv_export.status_code, 200)
        self.assertTrue(
            csv_export.headers["content-type"].startswith(("text/javascript", "application/javascript"))
        )
        self.assertIn("function buildCsv", csv_export.text)
        self.assertEqual(candidate_management.status_code, 200)
        self.assertIn("function filterCandidates", candidate_management.text)
        self.assertEqual(script.status_code, 200)
        self.assertTrue(
            script.headers["content-type"].startswith(("text/javascript", "application/javascript"))
        )
        self.assertIn('fetch("/api/geographic-discovery"', script.text)
        self.assertNotIn(".innerHTML", script.text)
        self.assertNotIn("source_path", script.text)

    def test_empty_discovery_is_returned_as_empty_candidate_arrays(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.json"
            digest = hashlib.sha256(FIXTURE_PATH.read_bytes()).hexdigest()
            manifest.write_text(
                json.dumps({"sha256": {"value": digest}}),
                encoding="utf-8",
            )
            index = SpatialIndex(
                Path(directory) / "fixture.sqlite3",
                FIXTURE_PATH,
                manifest,
            )
            index.build()
            app.dependency_overrides[get_worldwide_index] = lambda: index
            engine = DiscoveryEngine(
                dataset_path=FIXTURE_PATH,
                manifest_path=Path(directory) / "missing-manifest.json",
                candidate_limit=2,
            )
            app.dependency_overrides[get_discovery_engine] = lambda: engine
            response = self.client.post(
                "/api/geographic-discovery",
                json={"latitude": 80, "longitude": 80, "radius_km": 1},
            )

        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result["total_candidate_count"], 0)
        self.assertEqual(result["candidates"]["ipv4"], [])
        self.assertEqual(result["candidates"]["ipv6"], [])

    def test_ip_range_classification_endpoint_is_read_only_and_marks_mixed_ranges(self) -> None:
        response = self.client.post(
            "/api/classification/range",
            json={"ip_start": "192.0.1.255", "ip_end": "192.0.3.0"},
        )

        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result["classification"], "mixed")
        self.assertIsNone(result["globally_routable"])
        self.assertTrue(result["contains_globally_routable_addresses"])
        self.assertTrue(result["has_special_purpose_overlap"])
        self.assertEqual(
            result["authorization_to_scan"],
            "not_assessed",
        )
        self.assertEqual(
            result["registry_version"],
            "IANA IPv4 2026-12-08; IPv6 2025-10-09",
        )
        self.assertIn(
            "192.0.2.0/24",
            [overlap["network"] for overlap in result["special_purpose_overlaps"]],
        )
        self.assertEqual(
            self.client.post(
                "/api/classification/range",
                json={"ip_start": "192.0.2.2", "ip_end": "192.0.2.1"},
            ).status_code,
            422,
        )

    def test_batch_classification_preserves_ipv4_ipv6_and_mixed_ranges(self) -> None:
        ranges = [
            {
                "record_index": 0,
                "ip_start": "10.0.0.0",
                "ip_end": "10.255.255.255",
            },
            {
                "record_index": 1,
                "ip_start": "192.0.1.255",
                "ip_end": "192.0.2.1",
            },
            {
                "record_index": 2,
                "ip_start": "2001:db8::",
                "ip_end": "2001:db8::ffff",
            },
        ]
        with patch("web.backend.app.run_nmap_scan") as run_nmap_scan:
            response = self.client.post(
                "/api/classification/ranges",
                json={"ranges": ranges},
            )

        self.assertEqual(response.status_code, 200, response.text)
        classifications = response.json()["ranges"]
        self.assertEqual([item["record_index"] for item in classifications], [0, 1, 2])
        self.assertEqual([item["ip_start"] for item in classifications], [
            "10.0.0.0",
            "192.0.1.255",
            "2001:db8::",
        ])
        self.assertEqual(classifications[0]["address_family"], 4)
        self.assertEqual(classifications[0]["classification"], "private")
        self.assertEqual(classifications[1]["classification"], "mixed")
        self.assertEqual(classifications[2]["address_family"], 6)
        self.assertEqual(classifications[2]["classification"], "special_purpose")
        self.assertTrue(classifications[1]["has_special_purpose_overlap"])
        self.assertTrue(all(
            item["authorization_to_scan"] == "not_assessed"
            for item in classifications
        ))
        run_nmap_scan.assert_not_called()

    def test_batch_classification_rejects_bad_rows_and_oversized_batches(self) -> None:
        invalid = self.client.post(
            "/api/classification/ranges",
            json={
                "ranges": [
                    {"record_index": 0, "ip_start": "192.0.2.1", "ip_end": "2001:db8::1"}
                ]
            },
        )
        duplicate_indices = self.client.post(
            "/api/classification/ranges",
            json={
                "ranges": [
                    {"record_index": 0, "ip_start": "192.0.2.1", "ip_end": "192.0.2.1"},
                    {"record_index": 0, "ip_start": "2001:db8::1", "ip_end": "2001:db8::1"},
                ]
            },
        )
        oversized = self.client.post(
            "/api/classification/ranges",
            json={
                "ranges": [
                    {"record_index": index, "ip_start": "192.0.2.1", "ip_end": "192.0.2.1"}
                    for index in range(10_001)
                ]
            },
        )

        self.assertEqual(invalid.status_code, 422)
        self.assertEqual(duplicate_indices.status_code, 422)
        self.assertEqual(oversized.status_code, 422)

    def test_worldwide_index_unavailable_returns_service_unavailable(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            unavailable_index = SpatialIndex(
                Path(directory) / "missing.sqlite3",
                FIXTURE_PATH,
                Path(directory) / "missing-manifest.json",
            )
            app.dependency_overrides[get_worldwide_index] = lambda: unavailable_index
            try:
                response = self.client.get(
                    "/api/worldwide/aggregates",
                    params={
                        "west": -180,
                        "south": -90,
                        "east": 180,
                        "north": 90,
                        "zoom": 5,
                    },
                )
            finally:
                app.dependency_overrides.pop(get_worldwide_index, None)
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("sqlite3", response.text.lower())

    def test_worldwide_fixture_aggregates_and_records_are_bounded(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.json"
            digest = hashlib.sha256(FIXTURE_PATH.read_bytes()).hexdigest()
            manifest.write_text(
                json.dumps({
                    "sha256": {"value": digest},
                    "verification_status": {
                        "full_streaming_validation": {
                            "status": "completed",
                            "records_read": 4,
                            "valid_records": 4,
                        },
                    },
                }),
                encoding="utf-8",
            )
            index = SpatialIndex(
                Path(directory) / "fixture.sqlite3",
                FIXTURE_PATH,
                manifest,
            )
            index.build()
            app.dependency_overrides[get_worldwide_index] = lambda: index
            countries = self.client.get("/api/worldwide/countries")
            country_summaries = self.client.get(
                "/api/worldwide/country-summaries",
                params={"family": "all"},
            )
            filtered_country_summaries = self.client.get(
                "/api/worldwide/country-summaries",
                params={"family": "ipv6", "country": "US"},
            )
            missing_country_summaries = self.client.get(
                "/api/worldwide/country-summaries",
                params={"country": "ZZ"},
            )
            aggregates = self.client.get(
                "/api/worldwide/aggregates",
                params={
                    "west": -180,
                    "south": -90,
                    "east": 180,
                    "north": 90,
                    "zoom": 10,
                    "family": "all",
                    "country": "US",
                    "limit": 500,
                },
            )
            records = self.client.get(
                "/api/worldwide/records",
                params={
                    "west": -180,
                    "south": -90,
                    "east": 180,
                    "north": 90,
                    "family": "ipv6",
                    "country": "US",
                    "limit": 1,
                    "offset": 0,
                },
            )
            no_country_records = self.client.get(
                "/api/worldwide/records",
                params={
                    "west": -180,
                    "south": -90,
                    "east": 180,
                    "north": 90,
                    "country": "ZZ",
                },
            )
        self.assertEqual(countries.status_code, 200, countries.text)
        self.assertEqual(countries.json()["countries"], ["US"])
        self.assertEqual(country_summaries.status_code, 200, country_summaries.text)
        summary_payload = country_summaries.json()
        self.assertEqual(summary_payload["database_record_count"], 4)
        self.assertEqual(summary_payload["summary_count"], 1)
        self.assertEqual(
            summary_payload["summaries"],
            [{
                "country_code": "US",
                "total_count": 4,
                "ipv4_count": 3,
                "ipv6_count": 1,
            }],
        )
        self.assertEqual(
            filtered_country_summaries.json()["summaries"],
            [{
                "country_code": "US",
                "total_count": 4,
                "ipv4_count": 3,
                "ipv6_count": 1,
            }],
        )
        self.assertEqual(filtered_country_summaries.json()["family"], "ipv6")
        self.assertEqual(missing_country_summaries.json()["summaries"], [])
        self.assertEqual(aggregates.status_code, 200, aggregates.text)
        aggregate_payload = aggregates.json()
        self.assertEqual(aggregate_payload["index_status"], "available")
        self.assertLessEqual(len(aggregate_payload["aggregates"]), 500)
        self.assertEqual(records.status_code, 200, records.text)
        self.assertEqual(records.json()["database_record_count"], 4)
        record_payload = records.json()
        self.assertEqual(record_payload["returned_count"], 1)
        self.assertEqual(record_payload["total_count"], 1)
        self.assertEqual(record_payload["ipv4_count"], 0)
        self.assertEqual(record_payload["ipv6_count"], 1)
        self.assertEqual(record_payload["records"][0]["address_family"], 6)
        self.assertEqual(no_country_records.status_code, 200, no_country_records.text)
        self.assertEqual(no_country_records.json()["total_count"], 0)


if __name__ == "__main__":
    unittest.main()
