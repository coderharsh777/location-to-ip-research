"""Request and response models for the geographic discovery API."""

from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictFloat,
    StrictInt,
    StrictStr,
)


class AuthorizedToolScanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target: StrictStr
    authorization_scope: StrictStr
    authorization_confirmed: StrictBool


class AuthorizedTargetReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target: StrictStr
    candidate_ip_start: StrictStr
    candidate_ip_end: StrictStr
    authorization_scope: StrictStr = Field(min_length=1, max_length=1000)
    authorization_confirmed: StrictBool


class SpiderFootInvestigationRequest(AuthorizedToolScanRequest):
    modules: list[StrictStr]


class GeographicDiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    latitude: StrictFloat
    longitude: StrictFloat
    radius_km: StrictFloat


class IPRangeClassificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ip_start: StrictStr
    ip_end: StrictStr


class SpecialPurposeOverlapResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    network: str
    name: str
    globally_reachable: bool | None


class IPRangeClassificationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ip_start: str
    ip_end: str
    address_family: Literal[4, 6]
    classification: Literal[
        "global",
        "private",
        "loopback",
        "link_local",
        "multicast",
        "reserved",
        "unspecified",
        "special_purpose",
        "mixed",
    ]
    categories: list[str]
    start_classification: str
    end_classification: str
    globally_routable: bool | None
    contains_globally_routable_addresses: bool
    has_special_purpose_overlap: bool
    special_purpose_overlaps: list[SpecialPurposeOverlapResponse]
    registry_version: str
    registry_sources: list[str]
    authorization_to_scan: Literal["not_assessed"]
    limitations: list[str]


class AuthorizedTargetReviewResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    candidate_ip_start: str
    candidate_ip_end: str
    target: str
    address_family: Literal[4, 6]
    ip_classification: IPRangeClassificationResponse
    allowlist_status: Literal["exact_ip_allowlisted"]
    authorization_status: Literal["user_attested_not_independently_verified"]
    nmap_enabled: bool
    nmap_available: bool
    scan_can_be_started: bool
    scan_status: Literal[
        "nmap_disabled",
        "nmap_unavailable",
        "ready_for_separate_manual_initiation",
    ]
    scan_performed: Literal[False]
    profile: str
    limitations: list[str]


class IndexedIPRangeClassificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_index: StrictInt = Field(ge=0)
    ip_start: StrictStr
    ip_end: StrictStr


class IPRangeClassificationBatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ranges: list[IndexedIPRangeClassificationRequest] = Field(
        min_length=1,
        max_length=10_000,
    )


class IndexedIPRangeClassificationResponse(IPRangeClassificationResponse):
    record_index: int


class IPRangeClassificationBatchResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ranges: list[IndexedIPRangeClassificationResponse]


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
    database_record_count: int | None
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


class WorldwideAggregateResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    latitude: float
    longitude: float
    total_count: int
    ipv4_count: int
    ipv6_count: int
    grid_size: float


class WorldwideRecordResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int
    source_row: int
    ip_start: str
    ip_end: str
    address_family: int
    continent: str | None
    country: str | None
    region: str | None
    city: str | None
    latitude: float
    longitude: float
    matching_method: str
    result_label: Literal["CANDIDATE_GEOGRAPHIC_ASSOCIATION"]
    geographic_accuracy_verified: Literal[False]


class WorldwideAggregatesResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    west: float
    south: float
    east: float
    north: float
    zoom: int
    family: str
    country: str | None
    grid_size: float
    total_aggregates: int
    aggregates: list[WorldwideAggregateResponse]
    index_status: Literal["available"]


class WorldwideRecordsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    west: float
    south: float
    east: float
    north: float
    family: str
    country: str | None
    limit: int
    offset: int
    returned_count: int
    total_count: int
    ipv4_count: int
    ipv6_count: int
    truncated: bool
    records: list[WorldwideRecordResponse]
    database_record_count: int | None
    index_status: Literal["available"]


class WorldwideCountriesResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    countries: list[str]
    index_status: Literal["available"]


class WorldwideCountrySummaryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    country_code: str
    total_count: int
    ipv4_count: int
    ipv6_count: int


class WorldwideCountrySummariesResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    country: str | None
    family: str
    summary_count: int
    summaries: list[WorldwideCountrySummaryResponse]
    database_record_count: int | None
    index_status: Literal["available"]
