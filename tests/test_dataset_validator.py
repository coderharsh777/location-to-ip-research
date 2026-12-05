import csv
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
sys.path.insert(0, str(SOURCE_ROOT))

from location_ip_research.dataset_validator import validate_csv, validate_rows


FIXTURES = PROJECT_ROOT / "tests" / "fixtures"


class DatasetValidatorTests(unittest.TestCase):
    def test_valid_ipv4_ipv6_and_missing_geography(self):
        report = validate_csv(FIXTURES / "valid_ipv4_ipv6.csv", sample_limit=None)
        self.assertEqual(report.records_read, 4)
        self.assertEqual(report.valid_records, 4)
        self.assertEqual(report.ipv4_records, 3)
        self.assertEqual(report.ipv6_records, 1)
        self.assertEqual(report.missing_geographic_values["city"], 1)
        self.assertEqual(report.missing_coordinates, 1)
        self.assertTrue(report.reached_end_of_file)

    def test_invalid_ip_reversed_mixed_family_and_bad_coordinates(self):
        report = validate_csv(FIXTURES / "invalid_records.csv", sample_limit=None)
        self.assertEqual(report.invalid_ip_addresses, 1)
        self.assertEqual(report.reversed_ranges, 1)
        self.assertEqual(report.mixed_address_families, 1)
        self.assertEqual(report.invalid_coordinates, 2)
        self.assertEqual(report.malformed_rows, 7)
        self.assertEqual(report.unknown_country_codes["ZZ"], 1)
        self.assertEqual(report.unknown_country_codes["QZ"], 1)

    def test_duplicate_and_overlapping_ranges(self):
        report = validate_csv(FIXTURES / "duplicate_overlap.csv", sample_limit=None)
        self.assertEqual(report.duplicate_ranges, 1)
        self.assertEqual(report.overlapping_ranges, 4)
        self.assertEqual(report.out_of_order_ranges, 0)
        self.assertTrue(report.range_overlap_check_complete)

    def test_sample_limit_is_respected(self):
        report = validate_csv(FIXTURES / "valid_ipv4_ipv6.csv", sample_limit=2)
        self.assertEqual(report.records_read, 2)
        self.assertFalse(report.reached_end_of_file)

    def test_out_of_order_ranges_flag_overlap_check_as_incomplete(self):
        rows = [
            ["10.0.1.0", "10.0.1.10", "NA", "US", "Test", "A", "40", "-75"],
            ["10.0.0.0", "10.0.0.10", "NA", "US", "Test", "B", "40", "-75"],
        ]
        report = validate_rows(rows, source="synthetic", sample_limit=None)
        self.assertEqual(report.out_of_order_ranges, 1)
        self.assertFalse(report.range_overlap_check_complete)

    def test_input_file_is_not_modified(self):
        fixture = FIXTURES / "valid_ipv4_ipv6.csv"
        before = fixture.read_bytes()
        validate_csv(fixture, sample_limit=None)
        self.assertEqual(fixture.read_bytes(), before)

    def test_bad_field_count_is_malformed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "malformed.csv"
            path.write_text("1.2.3.4,1.2.3.5\n", encoding="utf-8")
            report = validate_csv(path, sample_limit=None)
        self.assertEqual(report.records_read, 1)
        self.assertEqual(report.malformed_rows, 1)
        self.assertEqual(report.invalid_ip_addresses, 0)


if __name__ == "__main__":
    unittest.main()
