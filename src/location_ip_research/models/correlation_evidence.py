"""Milestone 003 synthetic evidence structures."""

from __future__ import annotations

import ipaddress
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Literal, Optional

from location_ip_research.services.ip_range_processor import validate_ip_range


EvidenceType = Literal[
    "GEOGRAPHIC",
    "ALLOCATION",
    "REGISTRATION",
    "ASN",
    "BGP",
    "OPERATOR_CONTEXT",
]

PermissionStatus = Literal[
    "APPROVED",
    "APPROVED_WITH_LIMITS",
    "PENDING_CLARIFICATION",
    "BLOCKED",
    "NOT_REVIEWED",
]


def parse_timezone_aware_timestamp(value: datetime | str) -> datetime:
    """Parse and normalize a timestamp without assigning UTC to naive values."""
    if isinstance(value, bool):
        raise ValueError("Timestamp must be a timezone-aware datetime or string")

    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValueError("Timestamp must not be empty")
        iso_text = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
        try:
            parsed = datetime.fromisoformat(iso_text)
        except ValueError as error:
            raise ValueError("Timestamp contains an invalid ISO 8601 string") from error
    else:
        raise TypeError("Timestamp must be a datetime or string")

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("Timestamp must include timezone information")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True)
class EvidenceEnvelope:
    evidence_id: str
    evidence_type: EvidenceType
    source_name: str
    source_record_reference: str
    source_url: Optional[str]
    retrieved_at_utc: datetime
    observed_at_utc: Optional[datetime] = None
    valid_from_utc: Optional[datetime] = None
    valid_until_utc: Optional[datetime] = None
    source_updated_at_utc: Optional[datetime] = None
    verification_status: str = "UNVERIFIED"
    freshness_status: str = "UNKNOWN"
    source_snapshot_id: Optional[str] = None
    source_lineage: Optional[str] = None
    independence_group: Optional[str] = None
    terms_status: str = "UNRESOLVED"
    source_permission_status: PermissionStatus = "NOT_REVIEWED"
    attribution: Optional[str] = None
    limitations: tuple[str, ...] = ()
    raw_payload_digest: Optional[str] = None
    retrieved_at_original_text: Optional[str] = None
    observed_at_original_text: Optional[str] = None
    valid_from_original_text: Optional[str] = None
    valid_until_original_text: Optional[str] = None
    source_updated_at_original_text: Optional[str] = None
    timestamp_precision: Optional[dict[str, str]] = None

    def __post_init__(self) -> None:
        if not isinstance(self.evidence_id, str) or not self.evidence_id.strip():
            raise ValueError("Evidence ID must be a non-empty string")
        if not isinstance(self.source_name, str) or not self.source_name.strip():
            raise ValueError("Source name must be a non-empty string")
        if not isinstance(self.source_record_reference, str):
            raise ValueError("Source record reference must be a string")
        if not isinstance(self.limitations, tuple):
            raise TypeError("Limitations must be a tuple")
        if any(not isinstance(item, str) for item in self.limitations):
            raise TypeError("Every limitation must be a string")
        if self.timestamp_precision is not None:
            if not isinstance(self.timestamp_precision, dict):
                raise TypeError("Timestamp precision must be a dictionary")
            if any(
                not isinstance(key, str) or not isinstance(value, str)
                for key, value in self.timestamp_precision.items()
            ):
                raise TypeError("Timestamp precision keys and values must be strings")

        timestamp_fields = (
            ("retrieved_at_utc", self.retrieved_at_utc),
            ("observed_at_utc", self.observed_at_utc),
            ("valid_from_utc", self.valid_from_utc),
            ("valid_until_utc", self.valid_until_utc),
            ("source_updated_at_utc", self.source_updated_at_utc),
        )
        for field_name, value in timestamp_fields:
            if value is not None:
                normalized = parse_timezone_aware_timestamp(value)
                if normalized.utcoffset() != timezone.utc.utcoffset(normalized):
                    raise ValueError(f"{field_name} must be timezone-aware")
                object.__setattr__(self, field_name, normalized)

    def as_dict(self) -> dict[str, Any]:
        result = asdict(self)
        for key in (
            "retrieved_at_utc",
            "observed_at_utc",
            "valid_from_utc",
            "valid_until_utc",
            "source_updated_at_utc",
        ):
            if result[key] is not None:
                result[key] = result[key].isoformat()
        return result


@dataclass(frozen=True)
class IPRange:
    address_family: int
    start_text: str
    end_text: str
    start_integer: int = 0
    end_integer: int = 0

    def __post_init__(self) -> None:
        if isinstance(self.address_family, bool) or not isinstance(
            self.address_family, int
        ):
            raise TypeError("Address family must be an integer")
        if not isinstance(self.start_text, str) or not isinstance(self.end_text, str):
            raise TypeError("IP range endpoints must be strings")

        validated = validate_ip_range(self.start_text, self.end_text)
        if validated.address_family != self.address_family:
            raise ValueError("Address family does not match the IP range endpoints")

        start = ipaddress.ip_address(validated.original_start.strip())
        end = ipaddress.ip_address(validated.original_end.strip())
        object.__setattr__(self, "start_integer", int(start))
        object.__setattr__(self, "end_integer", int(end))

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class AllocationRecord:
    registry: str
    resource_type: Literal["ipv4", "ipv6", "asn"]
    range_or_asn: IPRange | int | str
    allocation_status: str
    allocation_date: Optional[str]
    country_code_as_reported: Optional[str]
    source_snapshot_id: Optional[str]
    evidence_envelope: EvidenceEnvelope

    def __post_init__(self) -> None:
        if isinstance(self.range_or_asn, bool):
            raise TypeError("ASN values must not be booleans")
        if isinstance(self.range_or_asn, int) and self.range_or_asn <= 0:
            raise ValueError("ASN values must be positive")
        if not isinstance(self.registry, str) or not self.registry.strip():
            raise ValueError("Registry must be a non-empty string")

    def as_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["evidence_envelope"] = self.evidence_envelope.as_dict()
        if isinstance(self.range_or_asn, IPRange):
            result["range_or_asn"] = self.range_or_asn.as_dict()
        return result


@dataclass(frozen=True)
class RegistrationRecord:
    resource_type: Literal["ip_network", "autnum", "entity"]
    ip_range: Optional[IPRange]
    asn: Optional[int]
    registered_name: Optional[str]
    organization_identifier: Optional[str]
    registry: str
    registration_status: str
    registration_date: Optional[str]
    last_changed_date: Optional[str]
    related_entity_references: tuple[str, ...]
    evidence_envelope: EvidenceEnvelope

    def __post_init__(self) -> None:
        if self.asn is not None:
            if isinstance(self.asn, bool) or not isinstance(self.asn, int):
                raise TypeError("ASN must be an integer")
            if self.asn <= 0:
                raise ValueError("ASN must be positive")
        if not isinstance(self.related_entity_references, tuple):
            raise TypeError("Related entity references must be a tuple")
        if any(
            not isinstance(reference, str)
            for reference in self.related_entity_references
        ):
            raise TypeError("Every related entity reference must be a string")

    def as_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["evidence_envelope"] = self.evidence_envelope.as_dict()
        if self.ip_range is not None:
            result["ip_range"] = self.ip_range.as_dict()
        return result


@dataclass(frozen=True)
class ASNRecord:
    asn: int
    registered_holder_name: Optional[str]
    organization_identifier: Optional[str]
    description: Optional[str]
    country_code_as_reported: Optional[str]
    registry: str
    evidence_envelope: EvidenceEnvelope

    def __post_init__(self) -> None:
        if isinstance(self.asn, bool) or not isinstance(self.asn, int):
            raise TypeError("ASN must be an integer")
        if self.asn <= 0:
            raise ValueError("ASN must be positive")

    def as_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["evidence_envelope"] = self.evidence_envelope.as_dict()
        return result


@dataclass(frozen=True)
class BGPObservation:
    observed_prefix: str
    address_family: int
    origin_asns: tuple[int, ...]
    as_path: tuple[int, ...]
    collector: Optional[str]
    peer_identifier: Optional[str]
    observation_type: Literal["rib", "announce", "withdraw", "derived_api"]
    observed_at_utc: Optional[datetime]
    first_seen_at_utc: Optional[datetime]
    last_seen_at_utc: Optional[datetime]
    routing_status: Literal[
        "observed",
        "withdrawn",
        "not_seen_in_query",
        "unknown",
    ]
    beacon_or_measurement_event: Optional[bool]
    evidence_envelope: EvidenceEnvelope
    observed_at_original_text: Optional[str] = None
    first_seen_at_original_text: Optional[str] = None
    last_seen_at_original_text: Optional[str] = None
    timestamp_precision: Optional[dict[str, str]] = None

    def __post_init__(self) -> None:
        if isinstance(self.address_family, bool) or not isinstance(
            self.address_family, int
        ):
            raise TypeError("Address family must be an integer")
        if self.address_family not in (4, 6):
            raise ValueError("Address family must be 4 or 6")
        if not isinstance(self.observed_prefix, str):
            raise TypeError("Observed prefix must be a string")
        try:
            prefix = ipaddress.ip_network(self.observed_prefix, strict=True)
        except (TypeError, ValueError) as error:
            raise ValueError(
                "Observed prefix must be a canonical CIDR string"
            ) from error
        if prefix.version != self.address_family:
            raise ValueError("Observed prefix address family does not match")

        if not isinstance(self.origin_asns, tuple) or not isinstance(self.as_path, tuple):
            raise TypeError("Origin ASNs and AS path must be tuples")
        for asn in self.origin_asns:
            if isinstance(asn, bool) or not isinstance(asn, int) or asn <= 0:
                raise ValueError("Every origin ASN must be a positive integer")
        for asn in self.as_path:
            if isinstance(asn, bool) or not isinstance(asn, int) or asn <= 0:
                raise ValueError("Every AS path ASN must be a positive integer")
        if self.beacon_or_measurement_event is not None and not isinstance(
            self.beacon_or_measurement_event, bool
        ):
            raise TypeError("Beacon or measurement event must be boolean or unknown")
        if self.timestamp_precision is not None:
            if not isinstance(self.timestamp_precision, dict):
                raise TypeError("Timestamp precision must be a dictionary")
            if any(
                not isinstance(key, str) or not isinstance(value, str)
                for key, value in self.timestamp_precision.items()
            ):
                raise TypeError("Timestamp precision keys and values must be strings")

        for field_name in (
            "observed_at_utc",
            "first_seen_at_utc",
            "last_seen_at_utc",
        ):
            value = getattr(self, field_name)
            if value is not None:
                object.__setattr__(
                    self, field_name, parse_timezone_aware_timestamp(value)
                )

    def as_dict(self) -> dict[str, Any]:
        result = asdict(self)
        for key in ("observed_at_utc", "first_seen_at_utc", "last_seen_at_utc"):
            if result[key] is not None:
                result[key] = result[key].isoformat()
        result["evidence_envelope"] = self.evidence_envelope.as_dict()
        return result


@dataclass(frozen=True)
class OperatorContextRecord:
    organization_name: Optional[str]
    organization_type: Literal[
        "registered_holder",
        "network_operator",
        "transit",
        "access_isp",
        "hosting",
        "content",
        "exchange",
        "unknown",
    ]
    associated_asns: tuple[int, ...]
    organization_identifier: Optional[str]
    evidence_source: str
    relationship_basis: Optional[str]
    evidence_envelope: EvidenceEnvelope

    def __post_init__(self) -> None:
        if not isinstance(self.associated_asns, tuple):
            raise TypeError("Associated ASNs must be a tuple")
        for asn in self.associated_asns:
            if isinstance(asn, bool) or not isinstance(asn, int) or asn <= 0:
                raise ValueError("Every associated ASN must be a positive integer")
        if not isinstance(self.evidence_source, str):
            raise TypeError("Evidence source must be a string")

    def as_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["evidence_envelope"] = self.evidence_envelope.as_dict()
        return result
