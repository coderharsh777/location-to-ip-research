"""Request and response models for the geographic discovery API."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, StrictFloat


class GeographicDiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    latitude: StrictFloat
    longitude: StrictFloat
    radius_km: StrictFloat


class DatasetProvenanceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_path: str
    sha256: str | None
    source_url: str | None
    dataset_release_status: str
    source_url_status: str
    provenance_status: str
    local_provenance_status: str
    license_status: str
    attribution_status: str
    checksum_verification_status: str


class DiscoveryCandidateResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    search_id: str
    dataset_name: str
    dataset_release_identifier: str
    ip_start: str
    ip_end: str
    address_family: int
    continent: str | None
    country: str | None
    region: str | None
    city: str | None
    latitude: float
    longitude: float
    distance_km: float
    search_radius_km: float
    matching_method: str
    source_provenance: DatasetProvenanceResponse
    geographic_granularity: str
    evidence_limitations: list[str]
    result_label: Literal["CANDIDATE_GEOGRAPHIC_ASSOCIATION"]


class DiscoveryCandidatesByFamilyResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ipv4: list[DiscoveryCandidateResponse]
    ipv6: list[DiscoveryCandidateResponse]


class GeographicDiscoveryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    search_id: str
    latitude: float
    longitude: float
    search_radius_km: float
    dataset_name: str
    dataset_release_identifier: str
    provenance_status: str
    source_provenance: DatasetProvenanceResponse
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
    candidates: DiscoveryCandidatesByFamilyResponse
    geographic_accuracy_verified: Literal[False]
