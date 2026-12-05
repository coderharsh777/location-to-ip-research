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
)
from location_ip_research.models.correlation_result import (
    CorrelationResult,
    GeographicCandidateReference,
)
from location_ip_research.services.range_intersection import (
    classify_range_relation,
    intersect_bgp_observations,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIXTURE = PROJECT_ROOT / "tests" / "fixtures" / "milestone003_phase1_synthetic.json"


class CandidateMetadataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def make_reference(self, metadata):
        return GeographicCandidateReference(
            candidate_ref="synthetic-pk-candidate",
            search_id="synthetic-pk-search",
            original_candidate={
                "country_code": "PK",
                "synthetic": True,
                "ip_start": "198.51.100.10",
                "ip_end": "198.51.100.200",
            },
            input_candidate_set_complete=metadata["complete_input"],
            source_total_candidate_count=metadata["total"],
            source_returned_candidate_count=metadata["returned"],
            source_candidates_truncated=metadata["truncated"],
        )

    def test_complete_candidate_input(self):
        reference = self.make_reference(self.fixture["candidate_metadata"]["complete"])
        self.assertTrue(reference.input_candidate_set_complete)
        self.assertFalse(reference.source_candidates_truncated)

    def test_truncated_candidate_input_retains_counts(self):
        metadata = self.fixture["candidate_metadata"]["truncated"]
        reference = self.make_reference(metadata)
        self.assertFalse(reference.input_candidate_set_complete)
        self.assertTrue(reference.source_candidates_truncated)
        self.assertEqual(reference.source_total_candidate_count, 10)
        self.assertEqual(reference.source_returned_candidate_count, 3)
        self.assertLess(
            reference.source_returned_candidate_count,
            reference.source_total_candidate_count,
        )

    def test_inconsistent_truncation_metadata_is_rejected(self):
        for kwargs in (
            {
                "candidate_ref": "synthetic",
                "search_id": "synthetic",
                "original_candidate": {},
                "input_candidate_set_complete": True,
                "source_total_candidate_count": 3,
                "source_returned_candidate_count": 3,
                "source_candidates_truncated": True,
            },
            {
                "candidate_ref": "synthetic",
                "search_id": "synthetic",
                "original_candidate": {},
                "input_candidate_set_complete": False,
                "source_total_candidate_count": 3,
                "source_returned_candidate_count": 3,
                "source_candidates_truncated": False,
            },
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    GeographicCandidateReference(**kwargs)

    def test_retained_candidates_are_not_marked_exhaustive(self):
        metadata = self.fixture["candidate_metadata"]["truncated"]
        reference = self.make_reference(metadata)
        result = CorrelationResult(
            correlation_id="synthetic-pk-truncated",
            created_at_utc=datetime(2026, 1, 5, 0, 0, tzinfo=timezone.utc),
            geographic_candidate_reference=reference,
            input_candidate_set_complete=reference.input_candidate_set_complete,
            allocation_records=(),
            registration_records=(),
            asn_records=(),
            bgp_observations=(),
            operator_context_records=(),
            range_match_records=(),
            statuses=("INPUT_CANDIDATE_SET_TRUNCATED",),
            evidence_quality_dimensions={},
            agreement_state="UNKNOWN",
            freshness_summary={"status": "UNKNOWN"},
            unresolved_conflicts=(),
            missing_evidence=("Complete candidate set unavailable",),
            limitations=("Synthetic retained subset is not exhaustive",),
        )
        self.assertFalse(result.input_candidate_set_complete)
        self.assertIn(
            "Synthetic retained subset is not exhaustive",
            result.limitations,
        )


class RangeIntersectionIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def make_observation(self, evidence_id, prefix, collector, origins, observed_text,
                         envelope_record_reference=None):
        observed_at = datetime.fromisoformat(
            observed_text[:-1] + "+00:00"
            if observed_text.endswith("Z")
            else observed_text
        )
        envelope = EvidenceEnvelope(
            evidence_id=evidence_id,
            evidence_type="BGP",
            source_name=f"Synthetic {collector}",
            source_record_reference=envelope_record_reference
            or f"synthetic/{evidence_id}",
            source_url=None,
            retrieved_at_utc=datetime(2026, 1, 5, 1, 0, tzinfo=timezone.utc),
            observed_at_utc=observed_at,
            observed_at_original_text=observed_text,
            source_snapshot_id=f"synthetic-snapshot-{evidence_id}",
            source_lineage=f"Synthetic collector {collector}",
            independence_group=f"synthetic-{collector}",
            timestamp_precision={"observed_at": "second"},
        )
        address_family = 4 if ":" not in prefix else 6
        return BGPObservation(
            observed_prefix=prefix,
            address_family=address_family,
            origin_asns=tuple(origins),
            as_path=tuple(origins),
            collector=collector,
            peer_identifier=f"synthetic-peer-{collector}",
            observation_type="rib",
            observed_at_utc=observed_at,
            first_seen_at_utc=None,
            last_seen_at_utc=None,
            routing_status="observed",
            beacon_or_measurement_event=False,
            evidence_envelope=envelope,
            observed_at_original_text=observed_text,
            timestamp_precision={"observed_at": "second"},
        )

    def test_multiple_prefixes_intersect_one_ipv4_candidate(self):
        candidate = IPRange(4, "198.51.100.10", "198.51.100.200")
        observations = (
            self.make_observation(
                "ev-less", "198.51.100.0/24", "A", (64510,),
                "2026-01-01T00:00:00Z",
            ),
            self.make_observation(
                "ev-more", "198.51.100.64/26", "A", (64520, 64521),
                "2026-01-01T00:00:00Z",
            ),
        )
        matches = intersect_bgp_observations(candidate, observations)
        self.assertEqual(len(matches), 2)
        self.assertEqual(
            tuple(match.source_evidence_ids for match in matches),
            (("ev-less",), ("ev-more",)),
        )
        self.assertIn(
            matches[0].evidence_range_or_prefix,
            ("198.51.100.0/24", "198.51.100.64/26"),
        )
        self.assertIn(
            matches[1].evidence_range_or_prefix,
            ("198.51.100.0/24", "198.51.100.64/26"),
        )

    def test_moas_and_distinct_collectors_are_preserved(self):
        candidate = IPRange(4, "198.51.100.10", "198.51.100.200")
        observations = (
            self.make_observation(
                "ev-a", "198.51.100.0/24", "Synthetic-A", (64510,),
                "2026-01-01T00:00:00Z",
            ),
            self.make_observation(
                "ev-b", "198.51.100.0/24", "Synthetic-B", (64510, 64511),
                "2026-01-02T00:00:00Z",
            ),
        )
        matches = intersect_bgp_observations(candidate, observations)
        self.assertEqual(len(matches), 2)
        self.assertEqual(matches[1].source_evidence_ids, ("ev-b",))
        self.assertEqual(observations[1].origin_asns, (64510, 64511))
        self.assertNotEqual(
            observations[0].collector,
            observations[1].collector,
        )
        self.assertNotEqual(
            observations[0].observed_at_utc,
            observations[1].observed_at_utc,
        )

    def test_all_five_relationship_classifications_are_available(self):
        candidate = IPRange(4, "192.0.2.64", "192.0.2.127")
        relations = (
            classify_range_relation(
                IPRange(4, "192.0.2.0", "192.0.2.255"),
                "192.0.2.0/24",
            ),
            classify_range_relation(
                IPRange(4, "198.51.100.0", "198.51.100.255"),
                IPRange(4, "198.51.100.0", "198.51.100.255"),
            ),
            classify_range_relation(
                IPRange(4, "192.0.2.0", "192.0.2.255"),
                "192.0.2.64/26",
            ),
            classify_range_relation(
                IPRange(4, "192.0.2.100", "192.0.2.110"),
                "192.0.2.0/24",
            ),
            classify_range_relation(
                IPRange(4, "192.0.2.64", "192.0.2.100"),
                "192.0.2.96/27",
            ),
        )
        self.assertEqual(
            relations,
            (
                "EXACT_PREFIX_MATCH",
                "EXACT_RANGE_MATCH",
                "CANDIDATE_CONTAINS_PREFIX",
                "PREFIX_CONTAINS_CANDIDATE",
                "PARTIAL_RANGE_INTERSECTION",
            ),
        )

    def test_ipv6_integration_without_address_enumeration(self):
        candidate = IPRange(
            6,
            "2001:db8:1200:0::10",
            "2001:db8:1200:2:ffff:ffff:ffff:fffe",
        )
        observation = self.make_observation(
            "ev-ipv6",
            "2001:db8:1200:1::/64",
            "Synthetic-IPv6",
            (64530,),
            "2026-01-01T00:00:00Z",
        )
        matches = intersect_bgp_observations(candidate, (observation,))
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].candidate_range.address_family, 6)
        self.assertLess(matches[0].intersection_start, matches[0].intersection_end)

    def test_pakistan_pk_fixture_is_synthetic_not_location_evidence(self):
        geography = self.fixture["geographic_scope"]
        self.assertEqual(geography["country_code"], "PK")
        self.assertTrue(geography["synthetic"])
        self.assertFalse(geography["physical_location_verified"])
        self.assertEqual(
            tuple(self.fixture["ip_ranges"]["ipv4"]["candidate"]),
            ("198.51.100.10", "198.51.100.200"),
        )


if __name__ == "__main__":
    unittest.main()
