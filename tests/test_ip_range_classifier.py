"""Tests for read-only IP range classification and special-purpose overlaps."""

import ipaddress
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from location_ip_research.services.ip_range_classifier import classify_ip_range


class IPRangeClassifierTests(unittest.TestCase):
    def test_ipv4_global_endpoints_with_special_purpose_network_inside_are_mixed(self):
        start = ipaddress.ip_address("192.0.1.255")
        end = ipaddress.ip_address("192.0.3.0")
        self.assertTrue(start.is_global)
        self.assertTrue(end.is_global)

        result = classify_ip_range(str(start), str(end))

        self.assertEqual(result["classification"], "mixed")
        self.assertEqual(result["categories"], ["global", "special_purpose"])
        self.assertIsNone(result["globally_routable"])
        self.assertTrue(result["contains_globally_routable_addresses"])
        self.assertIn(
            "192.0.2.0/24",
            [overlap["network"] for overlap in result["special_purpose_overlaps"]],
        )

    def test_ipv6_global_endpoints_with_documentation_network_inside_are_mixed(self):
        start = ipaddress.ip_address("2001:db7::1")
        end = ipaddress.ip_address("2001:db9::1")
        self.assertTrue(start.is_global)
        self.assertTrue(end.is_global)

        result = classify_ip_range(str(start), str(end))

        self.assertEqual(result["classification"], "mixed")
        self.assertIsNone(result["globally_routable"])
        self.assertTrue(result["contains_globally_routable_addresses"])
        self.assertIn("special_purpose", result["categories"])
        self.assertIn(
            "2001:db8::/32",
            [overlap["network"] for overlap in result["special_purpose_overlaps"]],
        )

    def test_globally_reachable_special_address_is_not_mislabeled_non_global(self):
        result = classify_ip_range("192.0.0.9", "192.0.0.9")

        self.assertEqual(result["classification"], "global")
        self.assertTrue(result["has_special_purpose_overlap"])
        self.assertTrue(result["globally_routable"])
        self.assertTrue(
            any(
                overlap["network"] == "192.0.0.9/32"
                and overlap["globally_reachable"] is True
                for overlap in result["special_purpose_overlaps"]
            )
        )

    def test_address_categories_and_authorization_are_distinct(self):
        cases = (
            ("10.0.0.1", "10.0.0.10", "private"),
            ("127.0.0.1", "127.0.0.2", "loopback"),
            ("169.254.0.1", "169.254.0.2", "link_local"),
            ("224.0.0.1", "224.0.0.2", "multicast"),
            ("240.0.0.1", "240.0.0.2", "reserved"),
            ("0.0.0.0", "0.0.0.0", "unspecified"),
            ("2001:db8::1", "2001:db8::2", "special_purpose"),
        )
        for start, end, expected in cases:
            with self.subTest(start=start):
                result = classify_ip_range(start, end)
                self.assertEqual(result["classification"], expected)
                self.assertEqual(result["authorization_to_scan"], "not_assessed")

    def test_invalid_or_reversed_ranges_are_rejected(self):
        for start, end in (
            ("192.0.2.1", "2001:db8::1"),
            ("192.0.2.2", "192.0.2.1"),
            (" 192.0.2.1", "192.0.2.2"),
        ):
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    classify_ip_range(start, end)


if __name__ == "__main__":
    unittest.main()
