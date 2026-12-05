import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from location_ip_research.services.ip_range_processor import validate_ip_range


class IPRangeProcessorTests(unittest.TestCase):
    def test_ipv4_range_keeps_original_text(self):
        result = validate_ip_range(" 192.0.2.0 ", "192.0.2.255")
        self.assertEqual(result.address_family, 4)
        self.assertEqual(result.original_start, " 192.0.2.0 ")
        self.assertEqual(result.original_end, "192.0.2.255")

    def test_ipv6_range_is_not_converted_to_ipv4(self):
        result = validate_ip_range("2001:db8::", "2001:db8::ffff")
        self.assertEqual(result.address_family, 6)
        self.assertEqual(result.original_start, "2001:db8::")
        self.assertEqual(result.original_end, "2001:db8::ffff")

    def test_mixed_families_reversed_and_invalid_addresses_are_rejected(self):
        for start, end in (
            ("192.0.2.1", "2001:db8::1"),
            ("192.0.2.2", "192.0.2.1"),
            ("not-an-ip", "192.0.2.1"),
        ):
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    validate_ip_range(start, end)

    def test_large_range_is_retained_as_endpoints_without_expansion(self):
        result = validate_ip_range("::", "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff")
        self.assertEqual(result.address_family, 6)
        self.assertEqual(result.original_start, "::")
        self.assertEqual(
            result.original_end,
            "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff",
        )


if __name__ == "__main__":
    unittest.main()
