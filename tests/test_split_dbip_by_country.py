import csv
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from split_dbip_by_country import SplitError, split_dataset


class SplitDbipByCountryTests(unittest.TestCase):
    def test_splits_ipv4_ipv6_and_zz_preserving_country_order(self):
        rows = [
            ["1.0.0.0", "1.0.0.255", "AS", "IN", "DL", "Delhi", "28.6", "77.2"],
            ["2001:db8::", "2001:db8::ff", "AS", "ZZ", "", "", "", ""],
            ["1.0.1.0", "1.0.1.255", "AS", "IN", "MH", "Pune", "18.5", "73.8"],
            ["8.8.8.0", "8.8.8.255", "NA", "US", "CA", "Test", "37", "-122"],
        ]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "synthetic.csv"
            with source.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerows(rows)

            output_dir = root / "country_wise"
            report_path = root / "reports" / "validation.json"
            report = split_dataset(source, output_dir, report_path)

            with (output_dir / "IN.csv").open(
                "r", encoding="utf-8", newline=""
            ) as stream:
                self.assertEqual(list(csv.reader(stream)), [rows[0], rows[2]])
            with (output_dir / "ZZ.csv").open(
                "r", encoding="utf-8", newline=""
            ) as stream:
                self.assertEqual(list(csv.reader(stream)), [rows[1]])

            self.assertEqual(report["source_record_count"], 4)
            self.assertEqual(report["country_record_count"], 4)
            self.assertEqual(report["country_counts"], {"IN": 2, "US": 1, "ZZ": 1})
            self.assertTrue(report["country_counts_sum_matches_source"])
            self.assertTrue(report["all_source_records_accounted_for"])
            self.assertEqual(report["ipv4"], {
                "source": 3,
                "country_files": 3,
                "malformed": 0,
                "preserved": True,
            })
            self.assertEqual(report["ipv6"], {
                "source": 1,
                "country_files": 1,
                "malformed": 0,
                "preserved": True,
            })
            manifest = json.loads(
                (output_dir / "country_wise_manifest.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(
                {country["country_code"] for country in manifest["countries"]},
                {"IN", "US", "ZZ"},
            )
            self.assertTrue(all(len(country["sha256"]) == 64 for country in manifest["countries"]))
            for country in manifest["countries"]:
                country_file = output_dir / country["filename"]
                self.assertEqual(country["file_size_bytes"], country_file.stat().st_size)
                self.assertEqual(
                    country["sha256"],
                    hashlib.sha256(country_file.read_bytes()).hexdigest(),
                )
            self.assertTrue(report_path.is_file())

    def test_malformed_rows_are_preserved_and_counted(self):
        valid = "1.2.3.4,1.2.3.5,NA,US,CA,City,1,2\n"
        malformed = "2001:db8::1,2001:db8::2,EU,ZZ,only,five\n"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "synthetic.csv"
            source.write_bytes((valid + malformed).encode("utf-8"))

            report = split_dataset(source, root / "out")

            self.assertEqual(report["source_record_count"], 2)
            self.assertEqual(report["country_record_count"], 1)
            self.assertEqual(report["malformed_record_count"], 1)
            self.assertFalse(report["country_counts_sum_matches_source"])
            self.assertTrue(report["all_source_records_accounted_for"])
            self.assertTrue(report["malformed_rows_preserved"])
            self.assertEqual(report["ipv6"]["malformed"], 1)
            reject = json.loads(
                (root / "out" / "malformed_rows.jsonl").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(reject["line_number"], 2)
            self.assertEqual(reject["raw_line"], malformed)

    def test_refuses_to_overwrite_an_existing_country_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "synthetic.csv"
            source.write_text("1.2.3.4,1.2.3.5,NA,US,CA,City,1,2\n", encoding="utf-8")
            output_dir = root / "out"
            output_dir.mkdir()
            existing = output_dir / "US.csv"
            existing.write_text("keep me", encoding="utf-8")

            with self.assertRaises(SplitError):
                split_dataset(source, output_dir)

            self.assertEqual(existing.read_text(encoding="utf-8"), "keep me")


if __name__ == "__main__":
    unittest.main()
