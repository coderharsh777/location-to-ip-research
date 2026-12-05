"""Offline integer range and strict synthetic CIDR intersection helpers."""

from __future__ import annotations

import ipaddress
from typing import Iterable

from location_ip_research.models.correlation_evidence import (
    BGPObservation,
    IPRange,
)
from location_ip_research.models.correlation_result import (
    RangeMatchRecord,
    RangeRelation,
)


def validate_cidr_prefix(value: str) -> ipaddress.IPv4Network | ipaddress.IPv6Network:
    """Return a canonical CIDR network using strict validation."""
    if not isinstance(value, str):
        raise TypeError("CIDR prefix must be a string")
    if value != value.strip():
        raise ValueError("CIDR prefix must not contain surrounding whitespace")
    try:
        return ipaddress.ip_network(value, strict=True)
    except (TypeError, ValueError) as error:
        raise ValueError(
            f"CIDR prefix is malformed or noncanonical: {value}"
        ) from error


def calculate_inclusive_intersection(
    candidate_range: IPRange,
    evidence_range_or_prefix: IPRange | str,
) -> tuple[int, int] | None:
    """Return inclusive integer bounds for an overlap, or None."""
    if not isinstance(candidate_range, IPRange):
        raise TypeError("Candidate range must be an IPRange")

    if isinstance(evidence_range_or_prefix, str):
        evidence_prefix = validate_cidr_prefix(evidence_range_or_prefix)
        evidence_family = evidence_prefix.version
        evidence_start = int(evidence_prefix.network_address)
        evidence_end = int(evidence_prefix.broadcast_address)
        evidence_original = evidence_range_or_prefix
    elif isinstance(evidence_range_or_prefix, IPRange):
        evidence_family = evidence_range_or_prefix.address_family
        evidence_start = evidence_range_or_prefix.start_integer
        evidence_end = evidence_range_or_prefix.end_integer
        evidence_original = evidence_range_or_prefix
    else:
        raise TypeError("Evidence range or prefix must be an IPRange or string")

    if candidate_range.address_family != evidence_family:
        raise ValueError("Candidate and evidence ranges must use the same address family")

    if candidate_range.start_integer > evidence_end:
        return None
    if evidence_start > candidate_range.end_integer:
        return None

    return (
        max(candidate_range.start_integer, evidence_start),
        min(candidate_range.end_integer, evidence_end),
    )


def classify_range_relation(
    candidate_range: IPRange,
    evidence_range_or_prefix: IPRange | str,
) -> RangeRelation | None:
    """Classify one overlapping candidate/evidence pair."""
    intersection = calculate_inclusive_intersection(
        candidate_range, evidence_range_or_prefix
    )
    if intersection is None:
        return None

    candidate_start = candidate_range.start_integer
    candidate_end = candidate_range.end_integer

    if isinstance(evidence_range_or_prefix, str):
        prefix = validate_cidr_prefix(evidence_range_or_prefix)
        evidence_start = int(prefix.network_address)
        evidence_end = int(prefix.broadcast_address)
    else:
        evidence_start = evidence_range_or_prefix.start_integer
        evidence_end = evidence_range_or_prefix.end_integer

    if candidate_start == evidence_start and candidate_end == evidence_end:
        if isinstance(evidence_range_or_prefix, str):
            candidate_address = ipaddress.ip_address(
                candidate_range.start_text.strip()
            )
            candidate_network = ipaddress.ip_network(
                f"{candidate_address}/{prefix.prefixlen}",
                strict=True,
            )
            if candidate_network.version == candidate_address.version:
                if (
                    int(candidate_network.network_address) == candidate_start
                    and int(candidate_network.broadcast_address) == candidate_end
                ):
                    return "EXACT_PREFIX_MATCH"
            return "EXACT_RANGE_MATCH"
        return "EXACT_RANGE_MATCH"

    if evidence_start <= candidate_start and evidence_end >= candidate_end:
        return "PREFIX_CONTAINS_CANDIDATE"
    if candidate_start <= evidence_start and candidate_end >= evidence_end:
        return "CANDIDATE_CONTAINS_PREFIX"
    return "PARTIAL_RANGE_INTERSECTION"


def intersect_prefix(
    candidate_range: IPRange,
    observed_prefix: str,
    source_evidence_ids: tuple[str, ...] = (),
    *,
    observation_time_or_snapshot: str | None = None,
) -> RangeMatchRecord | None:
    """Create one match record for a synthetic prefix observation."""
    prefix_text = observed_prefix
    relation = classify_range_relation(candidate_range, prefix_text)
    if relation is None:
        return None
    intersection = calculate_inclusive_intersection(candidate_range, prefix_text)
    if intersection is None:
        return None
    return RangeMatchRecord(
        candidate_range=candidate_range,
        evidence_range_or_prefix=prefix_text,
        relation=relation,
        intersection_start=intersection[0],
        intersection_end=intersection[1],
        observation_time_or_snapshot=observation_time_or_snapshot,
        source_evidence_ids=source_evidence_ids,
    )


def intersect_bgp_observations(
    candidate_range: IPRange,
    observations: Iterable[BGPObservation],
) -> tuple[RangeMatchRecord, ...]:
    """Preserve every overlapping synthetic observation without deduplicating."""
    matches: list[RangeMatchRecord] = []
    for observation in observations:
        if not isinstance(observation, BGPObservation):
            raise TypeError("Every observation must be a BGPObservation")
        snapshot = (
            observation.observed_at_original_text
            or observation.evidence_envelope.observed_at_original_text
            or observation.evidence_envelope.source_snapshot_id
        )
        match = intersect_prefix(
            candidate_range,
            observation.observed_prefix,
            (observation.evidence_envelope.evidence_id,),
            observation_time_or_snapshot=snapshot,
        )
        if match is not None:
            matches.append(match)
    return tuple(matches)
