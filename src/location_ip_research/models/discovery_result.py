"""Typed result models for geographic IP-range discovery."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Optional


@dataclass(frozen=True)
class DatasetIdentity:
    dataset_name: str
    dataset_release_identifier: str
    source_path: str
    sha256: Optional[str]
    source_url: Optional[str]
    dataset_release_status: str
    source_url_status: str
    provenance_status: str
    local_provenance_status: str
    license_status: str
    attribution_status: str
    checksum_verification_status: str

    def provenance(self) -> dict[str, Any]:
        return {
            "source_path": self.source_path,
            "sha256": self.sha256,
            "source_url": self.source_url,
            "dataset_release_status": self.dataset_release_status,
            "source_url_status": self.source_url_status,
            "provenance_status": self.provenance_status,
            "local_provenance_status": self.local_provenance_status,
            "license_status": self.license_status,
            "attribution_status": self.attribution_status,
            "checksum_verification_status": self.checksum_verification_status,
        }


@dataclass(frozen=True)
class CandidateAssociation:
    search_id: str
    dataset_name: str
    dataset_release_identifier: str
    ip_start: str
    ip_end: str
    address_family: int
    continent: Optional[str]
    country: Optional[str]
    region: Optional[str]
    city: Optional[str]
    latitude: float
    longitude: float
    distance_km: float
    search_radius_km: float
    matching_method: str
    source_provenance: dict[str, Any]
    geographic_granularity: str
    evidence_limitations: tuple[str, ...]
    result_label: str = "CANDIDATE_GEOGRAPHIC_ASSOCIATION"

    def as_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["evidence_limitations"] = list(self.evidence_limitations)
        return result


@dataclass(frozen=True)
class DiscoveryResult:
    search_id: str
    latitude: float
    longitude: float
    search_radius_km: float
    dataset_name: str
    dataset_release_identifier: str
    provenance_status: str
    source_provenance: dict[str, Any]
    processing_duration_seconds: float
    records_examined: int
    candidate_records_found: int
    total_candidate_count: int
    returned_candidate_count: int
    candidates_truncated: bool
    ipv4_candidates: int
    ipv6_candidates: int
    skipped_missing_coordinates: int
    skipped_invalid_coordinates: int
    skipped_invalid_ip_ranges: int
    skipped_malformed_rows: int
    records_outside_radius: int
    candidates_ipv4: tuple[CandidateAssociation, ...]
    candidates_ipv6: tuple[CandidateAssociation, ...]
    geographic_accuracy_verified: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "search_id": self.search_id,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "search_radius_km": self.search_radius_km,
            "dataset_name": self.dataset_name,
            "dataset_release_identifier": self.dataset_release_identifier,
            "provenance_status": self.provenance_status,
            "source_provenance": self.source_provenance,
            "processing_duration_seconds": self.processing_duration_seconds,
            "records_examined": self.records_examined,
            "candidate_records_found": self.candidate_records_found,
            "total_candidate_count": self.total_candidate_count,
            "returned_candidate_count": self.returned_candidate_count,
            "candidates_truncated": self.candidates_truncated,
            "ipv4_candidates": self.ipv4_candidates,
            "ipv6_candidates": self.ipv6_candidates,
            "skipped_missing_coordinates": self.skipped_missing_coordinates,
            "skipped_invalid_coordinates": self.skipped_invalid_coordinates,
            "skipped_invalid_ip_ranges": self.skipped_invalid_ip_ranges,
            "skipped_malformed_rows": self.skipped_malformed_rows,
            "records_outside_radius": self.records_outside_radius,
            "candidates": {
                "ipv4": [candidate.as_dict() for candidate in self.candidates_ipv4],
                "ipv6": [candidate.as_dict() for candidate in self.candidates_ipv6],
            },
            "geographic_accuracy_verified": self.geographic_accuracy_verified,
        }
