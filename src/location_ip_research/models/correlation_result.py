"""Milestone 003 correlation result structures."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Literal, Optional

from location_ip_research.models.correlation_evidence import (
    ASNRecord,
    AllocationRecord,
    EvidenceEnvelope,
    IPRange,
    OperatorContextRecord,
    RegistrationRecord,
    BGPObservation,
    parse_timezone_aware_timestamp,
)
from location_ip_research.models.discovery_result import CandidateAssociation


RangeRelation = Literal[
    "EXACT_PREFIX_MATCH",
    "EXACT_RANGE_MATCH",
    "PREFIX_CONTAINS_CANDIDATE",
    "CANDIDATE_CONTAINS_PREFIX",
    "PARTIAL_RANGE_INTERSECTION",
]


@dataclass(frozen=True)
class GeographicCandidateReference:
    candidate_ref: str
    search_id: str
    original_candidate: CandidateAssociation | dict[str, Any]
    input_candidate_set_complete: bool
    source_total_candidate_count: int
    source_returned_candidate_count: int
    source_candidates_truncated: bool

    def __post_init__(self) -> None:
        if not isinstance(self.candidate_ref, str) or not self.candidate_ref.strip():
            raise ValueError("Candidate reference must be a non-empty string")
        if not isinstance(self.search_id, str) or not self.search_id.strip():
            raise ValueError("Search ID must be a non-empty string")
        if not isinstance(self.input_candidate_set_complete, bool):
            raise TypeError("Input candidate set completeness must be boolean")
        if not isinstance(self.source_candidates_truncated, bool):
            raise TypeError("Source candidates truncated must be boolean")

        for field_name in (
            "source_total_candidate_count",
            "source_returned_candidate_count",
        ):
            value = getattr(self, field_name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{field_name} must be an integer")
            if value < 0:
                raise ValueError(f"{field_name} must not be negative")

        if self.source_returned_candidate_count > self.source_total_candidate_count:
            raise ValueError(
                "Returned candidate count must not exceed total candidate count"
            )
        if (
            self.source_candidates_truncated
            and self.source_returned_candidate_count
            == self.source_total_candidate_count
        ):
            raise ValueError(
                "Truncated candidate input cannot have equal total and returned counts"
            )
        if not self.source_candidates_truncated:
            if self.source_returned_candidate_count != self.source_total_candidate_count:
                raise ValueError(
                    "Complete candidate input requires equal total and returned counts"
                )
            if not self.input_candidate_set_complete:
                raise ValueError(
                    "Complete candidate input cannot set input completeness false"
                )
        if self.source_candidates_truncated and self.input_candidate_set_complete:
            raise ValueError(
                "Truncated candidate input cannot set input completeness true"
            )

    def as_dict(self) -> dict[str, Any]:
        original = (
            self.original_candidate.as_dict()
            if isinstance(self.original_candidate, CandidateAssociation)
            else dict(self.original_candidate)
        )
        return {
            "candidate_ref": self.candidate_ref,
            "search_id": self.search_id,
            "original_candidate": original,
            "input_candidate_set_complete": self.input_candidate_set_complete,
            "source_total_candidate_count": self.source_total_candidate_count,
            "source_returned_candidate_count": self.source_returned_candidate_count,
            "source_candidates_truncated": self.source_candidates_truncated,
        }


@dataclass(frozen=True)
class RangeMatchRecord:
    candidate_range: IPRange
    evidence_range_or_prefix: IPRange | str
    relation: Optional[RangeRelation]
    intersection_start: Optional[int]
    intersection_end: Optional[int]
    covered_fraction: None = None
    observation_time_or_snapshot: Optional[str] = None
    source_evidence_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.candidate_range, IPRange):
            raise TypeError("Candidate range must be an IPRange")
        if not isinstance(self.evidence_range_or_prefix, (IPRange, str)):
            raise TypeError("Evidence range or prefix must be an IPRange or string")
        if self.covered_fraction is not None:
            raise ValueError("Covered fraction is not calculated in Phase 1")
        if not isinstance(self.source_evidence_ids, tuple):
            raise TypeError("Source evidence IDs must be a tuple")
        if any(
            not isinstance(evidence_id, str)
            for evidence_id in self.source_evidence_ids
        ):
            raise TypeError("Every source evidence ID must be a string")

        for field_name in ("intersection_start", "intersection_end"):
            value = getattr(self, field_name)
            if value is not None:
                if isinstance(value, bool) or not isinstance(value, int):
                    raise TypeError(f"{field_name} must be an integer")
                if value < 0:
                    raise ValueError(f"{field_name} must not be negative")
        if (
            self.intersection_start is not None
            and self.intersection_end is not None
            and self.intersection_start > self.intersection_end
        ):
            raise ValueError(
                "Intersection start must not be greater than intersection end"
            )

    def as_dict(self) -> dict[str, Any]:
        evidence = (
            self.evidence_range_or_prefix.as_dict()
            if isinstance(self.evidence_range_or_prefix, IPRange)
            else self.evidence_range_or_prefix
        )
        return {
            "candidate_range": self.candidate_range.as_dict(),
            "evidence_range_or_prefix": evidence,
            "relation": self.relation,
            "intersection_start": self.intersection_start,
            "intersection_end": self.intersection_end,
            "covered_fraction": self.covered_fraction,
            "observation_time_or_snapshot": self.observation_time_or_snapshot,
            "source_evidence_ids": list(self.source_evidence_ids),
        }


@dataclass(frozen=True)
class CorrelationResult:
    correlation_id: str
    created_at_utc: datetime
    geographic_candidate_reference: GeographicCandidateReference
    input_candidate_set_complete: bool
    allocation_records: tuple[AllocationRecord, ...]
    registration_records: tuple[RegistrationRecord, ...]
    asn_records: tuple[ASNRecord, ...]
    bgp_observations: tuple[BGPObservation, ...]
    operator_context_records: tuple[OperatorContextRecord, ...]
    range_match_records: tuple[RangeMatchRecord, ...]
    statuses: tuple[str, ...]
    evidence_quality_dimensions: dict[str, Any]
    agreement_state: str
    freshness_summary: dict[str, Any]
    unresolved_conflicts: tuple[str, ...]
    missing_evidence: tuple[str, ...]
    limitations: tuple[str, ...]
    created_at_original_text: Optional[str] = None
    created_at_precision: Optional[str] = None

    def __post_init__(self) -> None:
        if not isinstance(self.correlation_id, str) or not self.correlation_id.strip():
            raise ValueError("Correlation ID must be a non-empty string")
        if not isinstance(self.input_candidate_set_complete, bool):
            raise TypeError("Input candidate set completeness must be boolean")
        object.__setattr__(
            self,
            "created_at_utc",
            parse_timezone_aware_timestamp(self.created_at_utc),
        )

        tuple_fields = (
            ("allocation_records", AllocationRecord),
            ("registration_records", RegistrationRecord),
            ("asn_records", ASNRecord),
            ("bgp_observations", BGPObservation),
            ("operator_context_records", OperatorContextRecord),
            ("range_match_records", RangeMatchRecord),
        )
        for field_name, expected_type in tuple_fields:
            value = getattr(self, field_name)
            if not isinstance(value, tuple):
                raise TypeError(f"{field_name} must be a tuple")
            if any(not isinstance(item, expected_type) for item in value):
                raise TypeError(f"{field_name} contains an invalid record type")

        for field_name in (
            "statuses",
            "unresolved_conflicts",
            "missing_evidence",
            "limitations",
        ):
            value = getattr(self, field_name)
            if not isinstance(value, tuple):
                raise TypeError(f"{field_name} must be a tuple")
            if any(not isinstance(item, str) for item in value):
                raise TypeError(f"{field_name} values must be strings")
        if not isinstance(self.evidence_quality_dimensions, dict):
            raise TypeError("Evidence quality dimensions must be a dictionary")
        if not isinstance(self.freshness_summary, dict):
            raise TypeError("Freshness summary must be a dictionary")

    def as_dict(self) -> dict[str, Any]:
        return {
            "correlation_id": self.correlation_id,
            "created_at_utc": self.created_at_utc.isoformat(),
            "created_at_original_text": self.created_at_original_text,
            "created_at_precision": self.created_at_precision,
            "geographic_candidate_reference": (
                self.geographic_candidate_reference.as_dict()
            ),
            "input_candidate_set_complete": self.input_candidate_set_complete,
            "allocation_records": [
                record.as_dict() for record in self.allocation_records
            ],
            "registration_records": [
                record.as_dict() for record in self.registration_records
            ],
            "asn_records": [record.as_dict() for record in self.asn_records],
            "bgp_observations": [
                record.as_dict() for record in self.bgp_observations
            ],
            "operator_context_records": [
                record.as_dict() for record in self.operator_context_records
            ],
            "range_match_records": [
                record.as_dict() for record in self.range_match_records
            ],
            "statuses": list(self.statuses),
            "evidence_quality_dimensions": dict(self.evidence_quality_dimensions),
            "agreement_state": self.agreement_state,
            "freshness_summary": dict(self.freshness_summary),
            "unresolved_conflicts": list(self.unresolved_conflicts),
            "missing_evidence": list(self.missing_evidence),
            "limitations": list(self.limitations),
        }
