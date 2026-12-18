import json
import tempfile
import unittest
import gc
import hashlib
import json
import sqlite3
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from location_ip_research.services.spatial_index import (
    SpatialIndex,
    grid_size_for_zoom,
    validate_bbox,
)


class SpatialIndexTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.dataset = PROJECT_ROOT / "tests" / "fixtures" / "geographic_records.csv"
        manifest = self.root / "manifest.json"
        digest = hashlib.sha256(self.dataset.read_bytes()).hexdigest()
        manifest.write_text(json.dumps({"sha256": {"value": digest}}), encoding="utf-8")
        self.index = SpatialIndex(
            self.root / "worldwide.sqlite3",
            self.dataset,
            manifest,
        )

    def tearDown(self) -> None:
        gc.collect()
        self.temporary_directory.cleanup()

    def test_build_preserves_valid_ip_ranges_coordinates_and_family_counts(self) -> None:
        report = self.index.build()
        self.assertEqual(report.indexed_records, 4)
        self.assertEqual(report.ipv4_records, 3)
        self.assertEqual(report.ipv6_records, 1)
        self.assertGreater(report.disk_size_bytes, 0)
        self.assertGreaterEqual(report.duration_seconds, 0)
        self.assertGreaterEqual(report.peak_memory_bytes, 0)
        self.assertGreaterEqual(report.invalid_coordinates, 0)
        self.assertGreaterEqual(report.missing_coordinates, 0)
        self.assertTrue(self.index.available())

    def test_aggregate_query_is_zoom_dependent_and_family_aware(self) -> None:
        self.index.build()
        global_view = self.index.aggregates(-180, -90, 180, 90, 2, "all", 500)
        detailed_view = self.index.aggregates(-180, -90, 180, 90, 10, "all", 500)
        ipv6 = self.index.aggregates(-180, -90, 180, 90, 10, "ipv6", 500)
        self.assertTrue(global_view)
        self.assertTrue(detailed_view)
        self.assertEqual(sum(item["ipv6_count"] for item in ipv6), 1)
        self.assertEqual(grid_size_for_zoom(2), 4.0)
        self.assertEqual(grid_size_for_zoom(5), 0.25)
        self.assertEqual(grid_size_for_zoom(8), 0.05)
        self.assertEqual(grid_size_for_zoom(10), 0.05)

    def test_record_query_is_bounded_and_returns_source_fields(self) -> None:
        self.index.build()
        records, total = self.index.records(-180, -90, 180, 90, "all", 2, 0)
        self.assertEqual(total, 4)
        self.assertEqual(len(records), 2)
        self.assertTrue(all(set(("ip_start", "ip_end", "latitude", "longitude")).issubset(record) for record in records))

    def test_record_query_returns_exact_family_totals(self) -> None:
        self.index.build()
        records, total, counts = self.index.records_with_counts(
            -180, -90, 180, 90, "all", 2, 0,
        )
        self.assertEqual(len(records), 2)
        self.assertEqual(total, 4)
        self.assertEqual(counts, {"ipv4": 3, "ipv6": 1})

    def test_exact_ip_lookup_resolves_ipv4_and_ipv6_ranges(self) -> None:
        self.index.build()
        original_digest = hashlib.sha256(self.index.index_path.read_bytes()).hexdigest()

        ipv4 = self.index.lookup_ip("10.0.0.42")
        ipv6 = self.index.lookup_ip("2001:db8::1")
        final_digest = hashlib.sha256(self.index.index_path.read_bytes()).hexdigest()

        self.assertEqual(ipv4["ip_start"], "10.0.0.0")
        self.assertEqual(ipv4["ip_end"], "10.255.255.255")
        self.assertEqual(ipv4["city"], "Near City")
        self.assertEqual(ipv4["status"], "resolved")
        self.assertFalse(ipv4["geographic_accuracy_verified"])
        self.assertEqual(ipv6["ip_start"], "2001:db8::")
        self.assertEqual(ipv6["ip_end"], "2001:db8::ffff")
        self.assertEqual(ipv6["city"], "IPv6 City")
        self.assertEqual(self.index.lookup_ip("10.255.255.255")["city"], "Near City")
        self.assertEqual(self.index.lookup_ip("2001:db8::ffff")["city"], "IPv6 City")
        self.assertEqual(final_digest, original_digest)

    def test_exact_ip_lookup_selects_the_most_specific_overlapping_range(self) -> None:
        dataset = self.root / "overlapping-ranges.csv"
        dataset.write_text(
            "\n".join(
                (
                    "10.0.0.0,10.255.255.255,NA,US,Region,Broad,1,1",
                    "10.0.0.42,10.0.0.42,NA,CA,Region,Exact,2,2",
                )
            ),
            encoding="utf-8",
        )
        manifest = self.root / "overlapping-ranges-manifest.json"
        manifest.write_text(
            json.dumps({"sha256": {"value": hashlib.sha256(dataset.read_bytes()).hexdigest()}}),
            encoding="utf-8",
        )
        index = SpatialIndex(self.root / "overlapping-ranges.sqlite3", dataset, manifest)
        index.build()

        result = index.lookup_ip("10.0.0.42")

        self.assertEqual(result["country"], "CA")
        self.assertEqual(result["city"], "Exact")

    def test_exact_ip_lookup_leaves_conflicting_equal_ranges_unresolved(self) -> None:
        dataset = self.root / "ambiguous-ranges.csv"
        dataset.write_text(
            "\n".join(
                (
                    "10.0.0.42,10.0.0.42,NA,US,Region,First,1,1",
                    "10.0.0.42,10.0.0.42,NA,CA,Region,Second,2,2",
                )
            ),
            encoding="utf-8",
        )
        manifest = self.root / "ambiguous-ranges-manifest.json"
        manifest.write_text(
            json.dumps({"sha256": {"value": hashlib.sha256(dataset.read_bytes()).hexdigest()}}),
            encoding="utf-8",
        )
        index = SpatialIndex(self.root / "ambiguous-ranges.sqlite3", dataset, manifest)
        index.build()

        self.assertIsNone(index.lookup_ip("10.0.0.42"))

    def test_exact_ip_lookup_is_unresolved_for_unmatched_and_missing_coordinates(self) -> None:
        self.index.build()

        self.assertIsNone(self.index.lookup_ip("203.0.114.1"))
        self.assertIsNone(self.index.lookup_ip("203.0.113.1"))
        self.assertIsNone(self.index.lookup_ip("203.0.113.11"))
        self.assertIsNone(self.index.lookup_ip("2001:db8:1::1"))

    def test_exact_ip_lookup_rejects_invalid_addresses(self) -> None:
        with self.assertRaises(ValueError):
            self.index.lookup_ip("192.0.2.1/24")
        with self.assertRaises(ValueError):
            self.index.lookup_ip(" 192.0.2.1")

    def test_worldwide_queries_support_country_filter(self) -> None:
        self.index.build()
        countries = self.index.countries()
        self.assertEqual(countries, ["US"])

        aggregates = self.index.aggregates(
            -180, -90, 180, 90, 5, "all", 500, "US"
        )
        self.assertTrue(aggregates)
        filtered_aggregates = self.index.aggregates(
            -180, -90, 180, 90, 5, "all", 500, "ZZ"
        )
        self.assertEqual(filtered_aggregates, [])

        records, total = self.index.records(
            -180, -90, 180, 90, "ipv6", 500, 0, "US"
        )
        self.assertEqual(total, 1)
        self.assertEqual(records[0]["address_family"], 6)
        no_records, total = self.index.records(
            -180, -90, 180, 90, "all", 500, 0, "ZZ"
        )
        self.assertEqual((no_records, total), ([], 0))

    def test_unfiltered_aggregates_merge_country_cells(self) -> None:
        dataset = self.root / "multi-country.csv"
        dataset.write_text(
            "\n".join(
                (
                    "192.0.2.0,192.0.2.255,NA,US,Region,City,0,0",
                    "198.51.100.0,198.51.100.255,NA,CA,Region,City,0,0",
                )
            ),
            encoding="utf-8",
        )
        manifest = self.root / "multi-country-manifest.json"
        manifest.write_text(
            json.dumps({"sha256": {"value": hashlib.sha256(dataset.read_bytes()).hexdigest()}}),
            encoding="utf-8",
        )
        index = SpatialIndex(self.root / "multi-country.sqlite3", dataset, manifest)
        index.build()

        aggregates = index.aggregates(-180, -90, 180, 90, 5)
        self.assertEqual(len(aggregates), 1)
        self.assertEqual(aggregates[0]["total_count"], 2)
        self.assertEqual(aggregates[0]["ipv4_count"], 2)
        self.assertEqual(
            index.aggregates(-180, -90, 180, 90, 5, country="CA")[0]["total_count"],
            1,
        )

    def test_temporary_index_validation_rejects_rtree_mismatch(self) -> None:
        self.index.build()
        connection = sqlite3.connect(self.index.index_path)
        try:
            connection.execute("DELETE FROM geographic_rtree WHERE id = 1")
            with self.assertRaises(sqlite3.DatabaseError):
                self.index._validate_temporary_schema(connection)
        finally:
            connection.close()

    def test_invalid_bbox_zoom_family_and_limit_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            validate_bbox(-181, -90, 180, 90)
        with self.assertRaises(ValueError):
            validate_bbox(10, 10, 10, 20)
        with self.assertRaises(ValueError):
            grid_size_for_zoom(13)
        self.index.build()
        with self.assertRaises(ValueError):
            self.index.aggregates(-180, -90, 180, 90, 5, "ipv5", 500)
        with self.assertRaises(ValueError):
            self.index.records(-180, -90, 180, 90, "all", 501, 0)

    def test_missing_invalid_duplicate_and_boundary_records_are_reported_separately(self) -> None:
        dataset = self.root / "boundary_records.csv"
        dataset.write_text(
            "\n".join((
                "192.0.2.0,192.0.2.255,NA,US,Region,Boundary,-90,-180",
                "198.51.100.0,198.51.100.255,NA,US,Region,Boundary,90,180",
                "2001:db8::,2001:db8::ffff,NA,US,Region,IPv6,0,0",
                "203.0.113.0,203.0.113.255,NA,US,Region,Missing,,0",
                "203.0.113.0,203.0.113.255,NA,US,Region,Invalid,not-a-latitude,0",
                "192.0.2.0,192.0.2.255,NA,US,Region,Boundary,-90,-180",
            )),
            encoding="utf-8",
        )
        manifest = self.root / "boundary-manifest.json"
        digest = hashlib.sha256(dataset.read_bytes()).hexdigest()
        manifest.write_text(json.dumps({"sha256": {"value": digest}}), encoding="utf-8")
        index = SpatialIndex(self.root / "boundary.sqlite3", dataset, manifest)
        report = index.build()
        self.assertEqual(report.indexed_records, 3)
        self.assertEqual(report.ipv4_records, 2)
        self.assertEqual(report.ipv6_records, 1)
        self.assertEqual(report.missing_coordinates, 1)
        self.assertEqual(report.invalid_coordinates, 1)
        self.assertEqual(report.duplicate_rows, 1)

        records, total = index.records(-180, -90, 180, 90, "all", 500, 0)
        self.assertEqual(total, 3)
        boundary, total = index.records(-180, -90, -179.9, -89.9, "ipv4", 500, 0)
        self.assertEqual(total, 1)

    def test_checksum_mismatch_and_concurrent_build_are_blocked(self) -> None:
        bad_manifest = self.root / "bad-manifest.json"
        bad_manifest.write_text(
            json.dumps({"sha256": {"value": "0" * 64}}),
            encoding="utf-8",
        )
        bad_index = SpatialIndex(self.root / "bad.sqlite3", self.dataset, bad_manifest)
        with self.assertRaises(ValueError):
            bad_index.build()
        lock_path = self.root / "concurrent.build.lock"
        with self.index._build_lock(lock_path):
            with self.assertRaises(RuntimeError):
                with self.index._build_lock(lock_path):
                    pass
        with self.assertRaisesRegex(OSError, "build-body failure"):
            with self.index._build_lock(lock_path):
                raise OSError("build-body failure")


if __name__ == "__main__":
    unittest.main()
