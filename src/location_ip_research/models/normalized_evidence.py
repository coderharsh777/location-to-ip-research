"""Normalized, source-aware evidence records for optional tool integrations."""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Literal, Mapping, TypeGuard


SourceTool = Literal["db-ip", "nmap", "spiderfoot"]
EvidenceType = Literal[
    "geographic_association",
    "registration_information",
    "routing_information",
    "observed_services",
    "osint_finding",
]
CollectionStatus = Literal["not_collected", "collected", "blocked", "failed"]

_SOURCE_EVIDENCE_TYPES = {
    "db-ip": {"geographic_association"},
    "nmap": {"observed_services"},
    "spiderfoot": {
        "registration_information",
        "routing_information",
        "osint_finding",
    },
}
_COLLECTION_STATUSES = {"not_collected", "collected", "blocked", "failed"}


def _is_source_tool(value: str) -> TypeGuard[SourceTool]:
    return value in _SOURCE_EVIDENCE_TYPES


def _is_evidence_type(value: str) -> TypeGuard[EvidenceType]:
    return value in {
        "geographic_association",
        "registration_information",
        "routing_information",
        "observed_services",
        "osint_finding",
    }


def _is_collection_status(value: str) -> TypeGuard[CollectionStatus]:
    return value in _COLLECTION_STATUSES


def _parse_observed_at(value: object) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValueError("observed_at must not be empty")
        iso_text = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
        try:
            parsed = datetime.fromisoformat(iso_text)
        except ValueError as error:
            raise ValueError("observed_at must be an ISO 8601 timestamp") from error
    else:
        raise TypeError("observed_at must be a datetime or ISO 8601 string")

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("observed_at must include timezone information")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True)
class NormalizedEvidence:
    evidence_id: str
    source_tool: SourceTool
    target: str
    evidence_type: EvidenceType
    observed_value: str
    observed_at: datetime
    confidence: float | None
    authorization_scope: str | None
    collection_status: CollectionStatus

    def __post_init__(self) -> None:
        for field_name in ("evidence_id", "target", "observed_value"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        if not isinstance(self.source_tool, str) or not _is_source_tool(
            self.source_tool
        ):
            raise ValueError("source_tool is not supported")
        if not isinstance(self.evidence_type, str) or not _is_evidence_type(
            self.evidence_type
        ):
            raise ValueError("evidence_type is not supported")
        if self.evidence_type not in _SOURCE_EVIDENCE_TYPES[self.source_tool]:
            raise ValueError("evidence_type is not valid for source_tool")
        if not isinstance(self.collection_status, str) or not _is_collection_status(
            self.collection_status
        ):
            raise ValueError("collection_status is not supported")
        if self.authorization_scope is not None and (
            not isinstance(self.authorization_scope, str)
            or not self.authorization_scope.strip()
        ):
            raise ValueError("authorization_scope must be non-empty or None")
        if self.confidence is not None:
            if isinstance(self.confidence, bool) or not isinstance(
                self.confidence, (int, float)
            ):
                raise TypeError("confidence must be a number or None")
            if not math.isfinite(self.confidence) or not 0 <= self.confidence <= 1:
                raise ValueError("confidence must be finite and between 0 and 1")
        object.__setattr__(self, "observed_at", _parse_observed_at(self.observed_at))
        object.__setattr__(self, "evidence_id", self.evidence_id.strip())
        object.__setattr__(self, "target", self.target.strip())
        object.__setattr__(self, "observed_value", self.observed_value.strip())
        if self.authorization_scope is not None:
            object.__setattr__(
                self, "authorization_scope", self.authorization_scope.strip()
            )

    def as_dict(self) -> dict[str, object]:
        result = asdict(self)
        result["observed_at"] = self.observed_at.isoformat().replace("+00:00", "Z")
        return result


def normalize_evidence(record: Mapping[str, object]) -> NormalizedEvidence:
    """Validate field values and canonicalize timestamps and JSON observations."""
    if not isinstance(record, Mapping):
        raise TypeError("Evidence record must be a mapping")
    required_fields = {
        "evidence_id",
        "source_tool",
        "target",
        "evidence_type",
        "observed_value",
        "observed_at",
        "confidence",
        "authorization_scope",
        "collection_status",
    }
    missing_fields = required_fields.difference(record)
    if missing_fields:
        missing = ", ".join(sorted(missing_fields))
        raise ValueError(f"Evidence record is missing required fields: {missing}")

    source_tool = record.get("source_tool")
    evidence_type = record.get("evidence_type")
    collection_status = record.get("collection_status")
    if not isinstance(source_tool, str) or not isinstance(
        evidence_type, str
    ) or not isinstance(collection_status, str):
        raise TypeError("source_tool, evidence_type, and collection_status are required")
    normalized_source_tool = source_tool.strip().lower()
    normalized_evidence_type = evidence_type.strip().lower()
    normalized_collection_status = collection_status.strip().lower()
    if not _is_source_tool(normalized_source_tool):
        raise ValueError("source_tool is not supported")
    if not _is_evidence_type(normalized_evidence_type):
        raise ValueError("evidence_type is not supported")
    if not _is_collection_status(normalized_collection_status):
        raise ValueError("collection_status is not supported")

    observed_value = record.get("observed_value")
    if isinstance(observed_value, str):
        normalized_value = observed_value
    else:
        try:
            normalized_value = json.dumps(
                observed_value,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            )
        except (TypeError, ValueError) as error:
            raise ValueError("observed_value must be JSON-serializable") from error

    observed_at = _parse_observed_at(record.get("observed_at"))
    confidence = record.get("confidence")
    if confidence is not None and (
        isinstance(confidence, bool) or not isinstance(confidence, (int, float))
    ):
        raise TypeError("confidence must be a number or None")

    authorization_scope = record.get("authorization_scope")
    if authorization_scope is not None and not isinstance(authorization_scope, str):
        raise TypeError("authorization_scope must be a string or None")

    target = record.get("target")
    evidence_id = record.get("evidence_id")
    if not isinstance(target, str) or not isinstance(evidence_id, str):
        raise TypeError("evidence_id and target must be strings")

    return NormalizedEvidence(
        evidence_id=evidence_id,
        source_tool=normalized_source_tool,
        target=target,
        evidence_type=normalized_evidence_type,
        observed_value=normalized_value,
        observed_at=observed_at,
        confidence=confidence,
        authorization_scope=authorization_scope,
        collection_status=normalized_collection_status,
    )
