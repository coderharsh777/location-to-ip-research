import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from location_ip_research.models.discovery_result import DatasetIdentity
from location_ip_research.services.distance_calculator import haversine_distance_km
from location_ip_research.services.geographic_matcher import GeographicMatcher


DATASET = DatasetIdentity(
    dataset_name="Synthetic DB-IP fixture",
    dataset_release_identifier="test",
    source_path="synthetic.csv",
    sha256="test-sha",
    source_url=None,
    dataset_release_status="synthetic",
    source_url_status="synthetic",
    provenance_status="PATH_MATCH",
    local_provenance_status="synthetic",
    license_status="synthetic",
    attribution_status="synthetic",
    checksum_verification_status="synthetic",
)


def row(start="10.0.0.0", end="10.0.0.255", lat="0", lon="0", city="Example"):
    return [start, end, "NA", "US", "Region", city, lat, lon]


class GeographicMatcherTests(unittest.TestCase):
    def setUp(self):
        self.matcher = GeographicMatcher()
        self.options = {
            "search_id": "test-search",
            "search_latitude": 0.0,
            "search_longitude": 0.0,
            "search_radius_km": 10.0,
            "dataset": DATASET,
        }

    def test_valid_ipv4_association_preserves_range_and_provenance(self):
        outcome = self.matcher.match_row(
            row("10.0.0.0", "10.255.255.255"),
            **self.options,
        )
        self.assertEqual(outcome.skip_reasons, ())
        self.assertEqual(outcome.candidate.result_label, "CANDIDATE_GEOGRAPHIC_ASSOCIATION")
        self.assertEqual(outcome.candidate.ip_start, "10.0.0.0")
        self.assertEqual(outcome.candidate.ip_end, "10.255.255.255")
        self.assertEqual(outcome.candidate.address_family, 4)
        self.assertEqual(outcome.candidate.source_provenance["sha256"], "test-sha")
        self.assertEqual(outcome.candidate.geographic_granularity, "city_label_present")

    def test_valid_ipv6_association_remains_ipv6(self):
        outcome = self.matcher.match_row(
            row("2001:db8::", "2001:db8::ffff"),
            **self.options,
        )
        self.assertEqual(outcome.candidate.address_family, 6)
        self.assertEqual(outcome.candidate.ip_start, "2001:db8::")

    def test_outside_radius_is_not_a_candidate(self):
        outcome = self.matcher.match_row(row(lat="1"), **self.options)
        self.assertIsNone(outcome.candidate)
        self.assertEqual(outcome.skip_reasons, ("outside_radius",))

    def test_point_exactly_on_radius_boundary_is_included(self):
        distance = haversine_distance_km(0, 0, 0.1, 0)
        outcome = self.matcher.match_row(
            row(lat="0.1"),
            **{**self.options, "search_radius_km": distance},
        )
        self.assertIsNotNone(outcome.candidate)
        self.assertAlmostEqual(outcome.candidate.distance_km, distance)

    def test_missing_and_invalid_coordinates_are_skipped_separately(self):
        missing = self.matcher.match_row(row(lat="", lon=""), **self.options)
        invalid = self.matcher.match_row(row(lat="91", lon="0"), **self.options)
        self.assertEqual(missing.skip_reasons, ("missing_coordinates",))
        self.assertEqual(invalid.skip_reasons, ("invalid_coordinates",))

    def test_independent_skip_reasons_report_multiple_row_defects(self):
        outcome = self.matcher.match_row(
            row(start="bad-ip", lat="", lon="181"),
            **self.options,
        )
        self.assertEqual(
            outcome.skip_reasons,
            ("missing_coordinates", "invalid_coordinates", "invalid_ip_range"),
        )

    def test_invalid_ip_range_is_not_returned_as_candidate(self):
        outcome = self.matcher.match_row(
            row(start="192.0.2.2", end="192.0.2.1"),
            **self.options,
        )
        self.assertEqual(outcome.skip_reasons, ("invalid_ip_range",))

    def test_missing_city_stays_missing_not_centroid_imputed(self):
        outcome = self.matcher.match_row(
            row(city=""),
            **self.options,
        )
        self.assertIsNone(outcome.candidate.city)
        self.assertEqual(outcome.candidate.geographic_granularity, "region_label_present")


if __name__ == "__main__":
    unittest.main()
