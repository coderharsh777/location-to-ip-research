import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from location_ip_research.models.correlation_evidence import (
    BGPObservation,
    EvidenceEnvelope,
    IPRange,
    parse_timezone_aware_timestamp,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIXTURE = PROJECT_ROOT / "tests" / "fixtures" / "milestone003_phase1_synthetic.json"


class EvidenceEnvelopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def make_envelope(self, **overrides):
        values = {
            "evidence_id": "synthetic-envelope",
            "evidence_type": "BGP",
            "source_name": "Synthetic source",
            "source_record_reference": "synthetic/record/1",
            "source_url": None,
            "retrieved_at_utc": datetime(
                2026, 1, 1, 1, 0, tzinfo=timezone.utc
            ),
            "observed_at_utc": datetime(
                2026, 1, 1, 0, 0, tzinfo=timezone.utc
            ),
        }
        values.update(overrides)
        return EvidenceEnvelope(**values)

    def test_valid_synthetic_evidence_and_missing_source_metadata(self):
        evidence = self.make_envelope(
            source_lineage=None,
            independence_group=None,
            source_snapshot_id=None,
            attribution=None,
        )
        self.assertIsNone(evidence.source_url)
        self.assertIsNone(evidence.source_lineage)
        self.assertIsNone(evidence.independence_group)
        self.assertIsNone(evidence.source_snapshot_id)
        self.assertIsNone(evidence.attribution)

    def test_redacted_evidence_is_preserved_as_redacted_not_removed(self):
        evidence = self.make_envelope(
            source_record_reference="[REDACTED]",
            source_name="[REDACTED]",
            limitations=("Contact fields redacted",),
        )
        self.assertEqual(evidence.source_record_reference, "[REDACTED]")
        self.assertEqual(evidence.source_name, "[REDACTED]")
        self.assertIn("Contact fields redacted", evidence.limitations)

    def test_timezone_aware_and_utc_offset_equivalence(self):
        zulu = parse_timezone_aware_timestamp("2026-01-01T00:00:00Z")
        offset = parse_timezone_aware_timestamp("2026-01-01T05:00:00+05:00")
        self.assertEqual(zulu, offset)
        self.assertEqual(zulu.utcoffset(), timezone.utc.utcoffset(zulu))

    def test_naive_and_invalid_timestamps_are_rejected(self):
        for value in (
            "2026-01-01T00:00:00",
            "2026-01-01",
            "not-a-timestamp",
            datetime(2026, 1, 1),
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_timezone_aware_timestamp(value)

    def test_original_precision_and_retrieval_observation_difference(self):
        evidence = self.make_envelope(
            retrieved_at_original_text="2026-01-01T01:00:00+01:00",
            observed_at_original_text="2026-01-01T00:00:00Z",
            timestamp_precision={"observed_at": "second"},
        )
        self.assertEqual(evidence.observed_at_original_text, "2026-01-01T00:00:00Z")
        self.assertEqual(evidence.retrieved_at_original_text, "2026-01-01T01:00:00+01:00")
        self.assertEqual(evidence.timestamp_precision["observed_at"], "second")
        self.assertNotEqual(evidence.retrieved_at_utc, evidence.observed_at_utc)

    def test_missing_observation_time_is_preserved_as_none(self):
        evidence = self.make_envelope(
            observed_at_utc=None,
            observed_at_original_text=None,
        )
        self.assertIsNone(evidence.observed_at_utc)
        self.assertIsNone(evidence.observed_at_original_text)

    def test_fixture_contains_pakistan_synthetic_metadata_only(self):
        geography = self.fixture["geographic_scope"]
        self.assertEqual(geography["country_code"], "PK")
        self.assertTrue(geography["synthetic"])
        self.assertFalse(geography["physical_location_verified"])


class IPRangeTests(unittest.TestCase):
    def test_ipv4_and_ipv6_ranges(self):
        ipv4 = IPRange(4, "198.51.100.10", "198.51.100.200")
        ipv6 = IPRange(
            6,
            "2001:db8:1200:0::10",
            "2001:db8:1200:2:ffff:ffff:ffff:fffe",
        )
        self.assertEqual(ipv4.address_family, 4)
        self.assertEqual(ipv6.address_family, 6)
        self.assertLess(ipv4.start_integer, ipv4.end_integer)
        self.assertLess(ipv6.start_integer, ipv6.end_integer)

    def test_integer_text_consistency(self):
        ipv4 = IPRange(4, "192.0.2.10", "192.0.2.20")
        self.assertEqual(
            ipv4.start_integer,
            int(__import__("ipaddress").ip_address(ipv4.start_text)),
        )
        self.assertEqual(
            ipv4.end_integer,
            int(__import__("ipaddress").ip_address(ipv4.end_text)),
        )

    def test_reversed_mixed_malformed_and_boolean_ranges_rejected(self):
        for args in (
            (4, "198.51.100.200", "198.51.100.10"),
            (4, "198.51.100.10", "2001:db8::10"),
            (6, "not-an-ip", "2001:db8::10"),
            (True, "198.51.100.10", "198.51.100.20"),
            (4, "198.51.100.10", "198.51.100.20"),
        ):
            address_family, start, end = args
            with self.subTest(args=args):
                if address_family is True:
                    with self.assertRaises((TypeError, ValueError)):
                        IPRange(address_family, start, end)
                elif args == (4, "198.51.100.10", "198.51.100.20"):
                    IPRange(address_family, start, end)
                else:
                    with self.assertRaises(ValueError):
                        IPRange(address_family, start, end)

    def test_ipv4_ipv6_mixed_family_rejected(self):
        with self.assertRaises(ValueError):
            IPRange(4, "198.51.100.10", "2001:db8::10")


class BGPObservationTests(unittest.TestCase):
    def make_observation(self, evidence_id, prefix, collector, origins, observed_text,
                         observation_type="rib", routing_status="observed"):
        envelope = EvidenceEnvelope(
            evidence_id=evidence_id,
            evidence_type="BGP",
            source_name=f"Synthetic {collector}",
            source_record_reference=f"synthetic/{evidence_id}",
            source_url=None,
            retrieved_at_utc=datetime(
                2026, 1, 5, 1, 0, tzinfo=timezone.utc
            ),
            observed_at_utc=parse_timezone_aware_timestamp(observed_text),
            observed_at_original_text=observed_text,
            timestamp_precision={"observed_at": "second"},
        )
        family = 4 if ":" not in prefix else 6
        return BGPObservation(
            observed_prefix=prefix,
            address_family=family,
            origin_asns=tuple(origins),
            as_path=tuple(origins),
            collector=collector,
            peer_identifier=f"synthetic-peer-{collector}",
            observation_type=observation_type,
            observed_at_utc=envelope.observed_at_utc,
            first_seen_at_utc=None,
            last_seen_at_utc=None,
            routing_status=routing_status,
            beacon_or_measurement_event=False,
            evidence_envelope=envelope,
            observed_at_original_text=observed_text,
            timestamp_precision={"observed_at": "second"},
        )

    def test_single_origin_and_moas(self):
        single = self.make_observation(
            "ev-single", "198.51.100.0/24", "A", (64510,),
            "2026-01-01T00:00:00Z",
        )
        moas = self.make_observation(
            "ev-moas", "198.51.100.0/24", "B", (64510, 64511),
            "2026-01-01T00:00:00Z",
        )
        self.assertEqual(single.origin_asns, (64510,))
        self.assertEqual(moas.origin_asns, (64510, 64511))

    def test_same_prefix_different_collectors_and_times_remain_separate(self):
        first = self.make_observation(
            "ev-a", "198.51.100.0/24", "A", (64510,),
            "2026-01-01T00:00:00Z",
        )
        second = self.make_observation(
            "ev-b", "198.51.100.0/24", "B", (64510,),
            "2026-01-02T00:00:00Z",
        )
        self.assertIsNot(first, second)
        self.assertEqual(first.observed_prefix, second.observed_prefix)
        self.assertNotEqual(first.collector, second.collector)
        self.assertNotEqual(first.observed_at_utc, second.observed_at_utc)

    def test_withdrawal_is_separate_event(self):
        withdrawal = self.make_observation(
            "ev-withdraw",
            "198.51.100.64/26",
            "A",
            (),
            "2026-01-03T00:00:00Z",
            observation_type="withdraw",
            routing_status="withdrawn",
        )
        self.assertEqual(withdrawal.observation_type, "withdraw")
        self.assertEqual(withdrawal.routing_status, "withdrawn")
        self.assertEqual(withdrawal.origin_asns, ())

    def test_conflicting_synthetic_observations_are_retained_separately(self):
        first = self.make_observation(
            "ev-conflict-a", "198.51.100.0/24", "A", (64510,),
            "2026-01-01T00:00:00Z",
        )
        second = self.make_observation(
            "ev-conflict-b", "198.51.100.0/24", "B", (64520,),
            "2026-01-01T00:00:00Z",
        )
        self.assertNotEqual(first.origin_asns, second.origin_asns)
        self.assertEqual(len((first, second)), 2)


if __name__ == "__main__":
    unittest.main()
