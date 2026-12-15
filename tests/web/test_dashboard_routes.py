"""Route tests for the local browser dashboard and its static assets."""

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from web.backend.app import app
from web.backend.services import get_discovery_engine
from location_ip_research.services.discovery_engine import DiscoveryEngine

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = PROJECT_ROOT / "tests" / "fixtures" / "geographic_records.csv"


class DashboardRouteTests(unittest.TestCase):
    def setUp(self) -> None:
        app.dependency_overrides.clear()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    def test_root_serves_dashboard_html(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers["content-type"].startswith("text/html"))
        self.assertIn("Location-to-IP Research System", response.text)
        self.assertIn('href="/static/styles.css"', response.text)
        self.assertIn('href="/static/vendor/leaflet/leaflet.css"', response.text)
        self.assertIn('src="/static/vendor/leaflet/leaflet.js"', response.text)
        self.assertIn('src="/static/csv-export.js"', response.text)
        self.assertIn('src="/static/map-view.js"', response.text)
        self.assertIn('src="/static/app.js"', response.text)
        self.assertIn('id="discovery-map"', response.text)
        self.assertNotIn("https://", response.text)

    def test_static_stylesheet_and_script_are_served(self) -> None:
        stylesheet = self.client.get("/static/styles.css")
        leaflet_stylesheet = self.client.get("/static/vendor/leaflet/leaflet.css")
        leaflet_script = self.client.get("/static/vendor/leaflet/leaflet.js")
        leaflet_license = self.client.get("/static/vendor/leaflet/LICENSE")
        map_view = self.client.get("/static/map-view.js")
        csv_export = self.client.get("/static/csv-export.js")
        script = self.client.get("/static/app.js")

        self.assertEqual(stylesheet.status_code, 200)
        self.assertTrue(stylesheet.headers["content-type"].startswith("text/css"))
        self.assertIn("color-scheme: dark", stylesheet.text)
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
        self.assertNotIn("tileLayer", map_view.text)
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
        self.assertEqual(script.status_code, 200)
        self.assertTrue(
            script.headers["content-type"].startswith(("text/javascript", "application/javascript"))
        )
        self.assertIn('fetch("/api/geographic-discovery"', script.text)
        self.assertNotIn(".innerHTML", script.text)
        self.assertNotIn("source_path", script.text)

    def test_empty_discovery_is_returned_as_empty_candidate_arrays(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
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


if __name__ == "__main__":
    unittest.main()
