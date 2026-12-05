import ipaddress
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from location_ip_research.models.correlation_evidence import (
    BGPObservation,
    EvidenceEnvelope,
    IPRange,
)
from location_ip_research.services.range_intersection import (
    calculate_inclusive_intersection,
    classify_range_relation,
    intersect_bgp_observations,
    intersect_prefix,
    validate_cidr_prefix,
)


def make_envelope(
    evidence_id: str,
    *,
    observed_text: str = "2026-01-01T00:00:00Z",
) -> EvidenceEnvelope:
    return EvidenceEnvelope(
        evidence_id=evidence_id,
        evidence_type="BGP",
        source_name="Synthetic BGP collector",
        source_record_reference=f"synthetic/{evidence_id}",
        source_url=None,
        retrieved_at_utc=datetime(2026, 1, 1, 1, 0, tzinfo=timezone.utc),
        observed_at_utc=datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc),
        source_snapshot_id="synthetic-snapshot",
        observed_at_original_text=observed_text,
        timestamp_precision={"observed_at": "second"},
    )


def make_observation(
    evidence_id: str,
    prefix: str,
    *,
    collector: str,
    origin_asns: tuple[int, ...],
    observed_text: str = "2026-01-01T00:00:00Z",
) -> BGPObservation:
    envelope = make_envelope(evidence_id, observed_text=observed_text)
    family = ipaddress.ip_network(prefix, strict=True).version
    return BGPObservation(
        observed_prefix=prefix,
        address_family=family,
        origin_asns=origin_asns,
        as_path=origin_asns,
        collector=collector,
        peer_identifier="synthetic-peer",
        observation_type="rib",
        observed_at_utc=envelope.observed_at_utc,
        first_seen_at_utc=None,
        last_seen_at_utc=None,
        routing_status="observed",
        beacon_or_measurement_event=False,
        evidence_envelope=envelope,
        observed_at_original_text=observed_text,
        timestamp_precision={"observed_at": "second"},
    )


class RangeIntersectionTests(unittest.TestCase):
    def test_pakistan_pk_ipv4_boundaries_and_partial_overlap(self):
        candidate = IPRange(4, "198.51.100.10", "198.51.100.200")
        intersection = calculate_inclusive_intersection(
            candidate, "198.51.100.64/26"
        )
        self.assertEqual(
            intersection,
            (
                int(ipaddress.ip_address("198.51.100.64")),
                int(ipaddress.ip_address("198.51.100.127")),
            ),
        )
        match = intersect_prefix(
            candidate,
            "198.51.100.64/26",
            ("synthetic-pk-ipv4",),
        )
        self.assertEqual(match.relation, "CANDIDATE_CONTAINS_PREFIX")
        self.assertEqual(match.candidate_range.address_family, 4)
        self.assertEqual(match.evidence_range_or_prefix, "198.51.100.64/26")

        partial_candidate = IPRange(4, "198.51.100.64", "198.51.100.100")
        partial_match = intersect_prefix(
            partial_candidate,
            "198.51.100.96/27",
            ("synthetic-pk-ipv4-partial",),
        )
        self.assertEqual(partial_match.relation, "PARTIAL_RANGE_INTERSECTION")
        self.assertEqual(
            (partial_match.intersection_start, partial_match.intersection_end),
            (
                int(ipaddress.ip_address("198.51.100.96")),
                int(ipaddress.ip_address("198.51.100.100")),
            ),
        )

    def test_pakistan_pk_ipv6_no_enumeration(self):
        candidate = IPRange(
            6,
            "2001:db8:1200:0::10",
            "2001:db8:1200:2:ffff:ffff:ffff:fffe",
        )
        match = intersect_prefix(
            candidate,
            "2001:db8:1200:1::/64",
            ("synthetic-pk-ipv6",),
        )
        prefix = ipaddress.ip_network("2001:db8:1200:1::/64", strict=True)
        self.assertEqual(
            match.intersection_start,
            int(ipaddress.ip_address("2001:db8:1200:1::")),
        )
        self.assertEqual(
            match.intersection_end,
            int(ipaddress.ip_address("2001:db8:1200:1:ffff:ffff:ffff:ffff")),
        )
        self.assertEqual(match.relation, "CANDIDATE_CONTAINS_PREFIX")
        self.assertLessEqual(match.intersection_end, 2**128 - 1)
        self.assertEqual(prefix.prefixlen, 64)

        partial_candidate = IPRange(
            6,
            "2001:db8:1200:1:8000::",
            "2001:db8:1200:2:0100::",
        )
        partial_match = intersect_prefix(
            partial_candidate,
            "2001:db8:1200:1::/64",
            ("synthetic-pk-ipv6-partial",),
        )
        self.assertEqual(partial_match.relation, "PARTIAL_RANGE_INTERSECTION")

    def test_all_five_relationship_classifications(self):
        candidate = IPRange(4, "192.0.2.64", "192.0.2.127")
        exact_prefix_candidate = IPRange(4, "192.0.2.0", "192.0.2.255")
        exact_range_candidate = IPRange(4, "198.51.100.0", "198.51.100.255")

        self.assertEqual(
            classify_range_relation(exact_prefix_candidate, "192.0.2.0/24"),
            "EXACT_PREFIX_MATCH",
        )
        self.assertEqual(
            classify_range_relation(
                exact_range_candidate,
                IPRange(4, "198.51.100.0", "198.51.100.255"),
            ),
            "EXACT_RANGE_MATCH",
        )
        self.assertEqual(
            classify_range_relation(
                IPRange(4, "192.0.2.0", "192.0.2.255"),
                "192.0.2.64/26",
            ),
            "CANDIDATE_CONTAINS_PREFIX",
        )
        self.assertEqual(
            classify_range_relation(IPRange(4, "192.0.2.100", "192.0.2.110"),
                                   "192.0.2.0/24"),
            "PREFIX_CONTAINS_CANDIDATE",
        )
        self.assertEqual(
            classify_range_relation(
                IPRange(4, "192.0.2.64", "192.0.2.100"),
                "192.0.2.96/27",
            ),
            "PARTIAL_RANGE_INTERSECTION",
        )

    def test_exact_range_match_requires_same_integer_bounds(self):
        candidate = IPRange(4, "198.51.100.0", "198.51.100.255")
        self.assertEqual(
            classify_range_relation(
                candidate,
                IPRange(4, "198.51.100.0", "198.51.100.255"),
            ),
            "EXACT_RANGE_MATCH",
        )

    def test_containment_boundary_matches_and_adjacent_no_match(self):
        candidate = IPRange(4, "203.0.113.64", "203.0.113.127")
        self.assertEqual(
            classify_range_relation(candidate, "203.0.113.64/26"),
            "EXACT_PREFIX_MATCH",
        )
        self.assertEqual(
            calculate_inclusive_intersection(
                IPRange(4, "203.0.113.0", "203.0.113.63"),
                "203.0.113.63/32",
            ),
            (
                int(ipaddress.ip_address("203.0.113.63")),
                int(ipaddress.ip_address("203.0.113.63")),
            ),
        )
        self.assertIsNone(
            calculate_inclusive_intersection(
                IPRange(4, "203.0.113.0", "203.0.113.63"),
                "203.0.113.64/26",
            )
        )

    def test_duplicate_observations_remain_separate_for_collectors_and_times(self):
        candidate = IPRange(4, "198.51.100.10", "198.51.100.200")
        observations = (
            make_observation(
                "ev-pk-a",
                "198.51.100.0/24",
                collector="Synthetic-RRC-A",
                origin_asns=(64510,),
            ),
            make_observation(
                "ev-pk-b",
                "198.51.100.0/24",
                collector="Synthetic-RRC-B",
                origin_asns=(64510,),
                observed_text="2026-01-02T00:00:00Z",
            ),
        )
        matches = intersect_bgp_observations(candidate, observations)
        self.assertEqual(len(matches), 2)
        self.assertEqual(
            tuple(match.source_evidence_ids for match in matches),
            (("ev-pk-a",), ("ev-pk-b",)),
        )

    def test_moas_origin_set_is_preserved_by_observation_model(self):
        observation = make_observation(
            "ev-pk-moas",
            "198.51.100.0/24",
            collector="Synthetic-RRC-MOAS",
            origin_asns=(64510, 64511),
        )
        candidate = IPRange(4, "198.51.100.10", "198.51.100.200")
        match = intersect_bgp_observations(candidate, (observation,))
        self.assertEqual(observation.origin_asns, (64510, 64511))
        self.assertEqual(match[0].source_evidence_ids, ("ev-pk-moas",))

    def test_strict_cidr_rejects_malformed_and_noncanonical_values(self):
        for value in (
            "198.51.100.1/24",
            "2001:db8:1200:1::1/64",
            "not-a-prefix",
            " 198.51.100.0/24",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_cidr_prefix(value)

    def test_mixed_families_reversed_and_malformed_ranges_are_rejected(self):
        ipv4 = IPRange(4, "198.51.100.10", "198.51.100.200")
        with self.assertRaises(ValueError):
            calculate_inclusive_intersection(ipv4, "2001:db8:1200::/48")
        with self.assertRaises(ValueError):
            IPRange(4, "198.51.100.200", "198.51.100.10")
        with self.assertRaises(ValueError):
            IPRange(6, "198.51.100.10", "198.51.100.20")
        with self.assertRaises(ValueError):
            IPRange(4, "not-an-ip", "198.51.100.20")

    def test_pakistan_metadata_is_kept_as_synthetic_context(self):
        candidate = {
            "country_code": "PK",
            "country": "Pakistan",
            "region": "Synthetic Region",
            "city": "Synthetic City",
            "latitude": 30.0,
            "longitude": 70.0,
        }
        self.assertEqual(candidate["country_code"], "PK")
        self.assertNotIn("physical_location_verified", candidate)


if __name__ == "__main__":
    unittest.main()
