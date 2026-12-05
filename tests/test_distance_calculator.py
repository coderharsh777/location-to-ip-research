import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from location_ip_research.services.distance_calculator import (
    DEFAULT_MAX_SEARCH_RADIUS_KM,
    EARTH_RADIUS_KM,
    haversine_distance_km,
    validate_coordinates,
    validate_max_radius,
    validate_radius,
)


class DistanceCalculatorTests(unittest.TestCase):
    def test_identical_coordinates_have_zero_distance(self):
        self.assertEqual(haversine_distance_km(23.0225, 72.5714, 23.0225, 72.5714), 0.0)

    def test_known_equatorial_one_degree_distance(self):
        distance = haversine_distance_km(0, 0, 0, 1)
        self.assertAlmostEqual(distance, 111.19508, places=4)
        self.assertAlmostEqual(distance, math.pi * EARTH_RADIUS_KM / 180, places=8)

    def test_antimeridian_distance_uses_short_path(self):
        self.assertLess(haversine_distance_km(0, 179.9, 0, -179.9), 23)

    def test_coordinates_are_bounded_and_finite(self):
        self.assertEqual(validate_coordinates(-90, 180), (-90.0, 180.0))
        for latitude, longitude in (
            (-90.1, 0),
            (90.1, 0),
            (0, -180.1),
            (0, 180.1),
            (float("nan"), 0),
            (0, float("nan")),
            (float("inf"), 0),
            (float("-inf"), 0),
            (0, float("inf")),
            (0, float("-inf")),
        ):
            with self.subTest(latitude=latitude, longitude=longitude):
                with self.assertRaises(ValueError):
                    validate_coordinates(latitude, longitude)

    def test_boolean_latitude_and_longitude_are_rejected(self):
        for latitude, longitude in ((True, 0), (False, 0), (0, True), (0, False)):
            with self.subTest(latitude=latitude, longitude=longitude):
                with self.assertRaises(ValueError):
                    validate_coordinates(latitude, longitude)

    def test_numeric_strings_remain_valid_inputs(self):
        self.assertEqual(validate_coordinates("1.5", "2.5"), (1.5, 2.5))
        self.assertEqual(validate_radius("5"), 5.0)

    def test_radius_must_be_positive_and_not_above_configured_maximum(self):
        self.assertEqual(validate_radius(5), 5.0)
        self.assertEqual(validate_radius(DEFAULT_MAX_SEARCH_RADIUS_KM), DEFAULT_MAX_SEARCH_RADIUS_KM)
        for radius in (
            0,
            -1,
            float("nan"),
            float("inf"),
            float("-inf"),
            "not-a-number",
            DEFAULT_MAX_SEARCH_RADIUS_KM + 0.1,
        ):
            with self.subTest(radius=radius):
                with self.assertRaises(ValueError):
                    validate_radius(radius)
        for radius in (True, False):
            with self.subTest(radius=radius):
                with self.assertRaises(ValueError):
                    validate_radius(radius)
        self.assertEqual(validate_radius(800, max_radius_km=1000), 800.0)

    def test_boolean_and_invalid_maximum_radius_are_rejected(self):
        for maximum in (True, False, 0, -1, float("nan"), float("inf"), float("-inf"), "invalid"):
            with self.subTest(maximum=maximum):
                with self.assertRaises(ValueError):
                    validate_max_radius(maximum)
        self.assertEqual(validate_max_radius("800"), 800.0)


if __name__ == "__main__":
    unittest.main()
