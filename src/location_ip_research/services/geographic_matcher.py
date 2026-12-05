"""Match one DB-IP row to a geographic search point."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence

from location_ip_research.dataset_validator import FIELD_NAMES
from location_ip_research.models.discovery_result import (
    CandidateAssociation,
    DatasetIdentity,
)
from location_ip_research.services.distance_calculator import (
    haversine_distance_km,
    validate_coordinates,
)
from location_ip_research.services.ip_range_processor import validate_ip_range


MATCHING_METHOD = "HAVERSINE_DISTANCE_TO_DBIP_RECORD_COORDINATE"
EVIDENCE_LIMITATIONS = (
    "This is an approximate database association, not verified physical location.",
    "The dataset provides no per-record geographic accuracy radius.",
    "A match does not prove that an IP range, device, user, or subscriber is within the search radius.",
)


@dataclass(frozen=True)
class MatchOutcome:
    candidate: Optional[CandidateAssociation]
    skip_reasons: tuple[str, ...]


def _coordinate(value: str, minimum: float, maximum: float) -> Optional[float]:
    if not value.strip():
        return None
    try:
        parsed = float(value)
    except ValueError:
        return float("nan")
    if not math.isfinite(parsed) or not minimum <= parsed <= maximum:
        return float("nan")
    return parsed


def _optional_text(value: str) -> Optional[str]:
    return value if value.strip() else None


def _geographic_granularity(
    city: Optional[str],
    region: Optional[str],
    country: Optional[str],
) -> str:
    if city:
        return "city_label_present"
    if region:
        return "region_label_present"
    if country:
        return "country_label_present"
    return "no_administrative_label"


class GeographicMatcher:
    """Apply coordinate distance and preserve the source row's range and labels."""

    def match_row(
        self,
        row: Sequence[str],
        *,
        search_id: str,
        search_latitude: float,
        search_longitude: float,
        search_radius_km: float,
        dataset: DatasetIdentity,
    ) -> MatchOutcome:
        if len(row) != len(FIELD_NAMES):
            return MatchOutcome(None, ("malformed_row",))

        values = dict(zip(FIELD_NAMES, row))
        latitude = _coordinate(values["lat"], -90.0, 90.0)
        longitude = _coordinate(values["lon"], -180.0, 180.0)
        skip_reasons = []
        if latitude is None or longitude is None:
            skip_reasons.append("missing_coordinates")
        if (
            latitude is not None and not math.isfinite(latitude)
            or longitude is not None and not math.isfinite(longitude)
        ):
            skip_reasons.append("invalid_coordinates")
        try:
            ip_range = validate_ip_range(values["ip_start"], values["ip_end"])
        except ValueError:
            ip_range = None
            skip_reasons.append("invalid_ip_range")

        if skip_reasons:
            return MatchOutcome(None, tuple(skip_reasons))
        if ip_range is None:
            raise RuntimeError("IP range validation succeeded without producing a range")

        distance = haversine_distance_km(
            search_latitude,
            search_longitude,
            latitude,
            longitude,
        )
        if distance > search_radius_km:
            return MatchOutcome(None, ("outside_radius",))

        country = _optional_text(values["country"])
        region = _optional_text(values["region"])
        city = _optional_text(values["city"])
        candidate = CandidateAssociation(
            search_id=search_id,
            dataset_name=dataset.dataset_name,
            dataset_release_identifier=dataset.dataset_release_identifier,
            ip_start=ip_range.original_start,
            ip_end=ip_range.original_end,
            address_family=ip_range.address_family,
            continent=_optional_text(values["continent"]),
            country=country,
            region=region,
            city=city,
            latitude=latitude,
            longitude=longitude,
            distance_km=distance,
            search_radius_km=search_radius_km,
            matching_method=MATCHING_METHOD,
            source_provenance=dataset.provenance(),
            geographic_granularity=_geographic_granularity(city, region, country),
            evidence_limitations=EVIDENCE_LIMITATIONS,
        )
        return MatchOutcome(candidate, ())
