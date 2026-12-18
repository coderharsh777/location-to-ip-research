"""Streaming geographic IP-range discovery over a headerless DB-IP CSV."""

from __future__ import annotations

import csv
import json
import math
import os
import time
import uuid
from pathlib import Path
from typing import Optional

from location_ip_research.models.discovery_result import (
    CandidateAssociation,
    DatasetIdentity,
    DiscoveryResult,
)
from location_ip_research.services.distance_calculator import (
    DEFAULT_MAX_SEARCH_RADIUS_KM,
    EARTH_RADIUS_KM,
    validate_coordinates,
    validate_max_radius,
    validate_radius,
)
from location_ip_research.services.geographic_matcher import GeographicMatcher
from location_ip_research.services.spatial_index import SpatialIndex


class DiscoveryEngine:
    """Stream source rows and retain no more than the configured candidate cap."""

    DEFAULT_CANDIDATE_LIMIT = 10_000

    def __init__(
        self,
        dataset_path: Path,
        manifest_path: Optional[Path] = None,
        *,
        max_radius_km: float = DEFAULT_MAX_SEARCH_RADIUS_KM,
        candidate_limit: int = DEFAULT_CANDIDATE_LIMIT,
        matcher: Optional[GeographicMatcher] = None,
    ) -> None:
        self.dataset_path = Path(dataset_path)
        self.manifest_path = Path(manifest_path) if manifest_path else None
        self.max_radius_km = validate_max_radius(max_radius_km)
        if isinstance(candidate_limit, bool) or not isinstance(candidate_limit, int):
            raise ValueError("candidate_limit must be a positive integer")
        if candidate_limit <= 0:
            raise ValueError("candidate_limit must be a positive integer")
        self.candidate_limit = candidate_limit
        self.matcher = matcher or GeographicMatcher()

    def discover(
        self,
        latitude: float,
        longitude: float,
        radius_km: float,
        *,
        search_id: Optional[str] = None,
    ) -> DiscoveryResult:
        search_latitude, search_longitude = validate_coordinates(latitude, longitude)
        radius = validate_radius(radius_km, self.max_radius_km)
        actual_search_id = search_id or str(uuid.uuid4())
        dataset = self._load_dataset_identity()
        started = time.perf_counter()

        ipv4_candidates: list[CandidateAssociation] = []
        ipv6_candidates: list[CandidateAssociation] = []
        counts = {
            "records_examined": 0,
            "total_candidate_count": 0,
            "ipv4_candidates": 0,
            "ipv6_candidates": 0,
            "skipped_missing_coordinates": 0,
            "skipped_invalid_coordinates": 0,
            "skipped_invalid_ip_ranges": 0,
            "skipped_malformed_rows": 0,
            "records_outside_radius": 0,
        }

        with self.dataset_path.open("r", encoding="utf-8-sig", newline="") as source:
            for row in csv.reader(source, strict=True):
                counts["records_examined"] += 1
                outcome = self.matcher.match_row(
                    row,
                    search_id=actual_search_id,
                    search_latitude=search_latitude,
                    search_longitude=search_longitude,
                    search_radius_km=radius,
                    dataset=dataset,
                )
                if outcome.candidate is not None:
                    counts["total_candidate_count"] += 1
                    if outcome.candidate.address_family == 4:
                        counts["ipv4_candidates"] += 1
                    else:
                        counts["ipv6_candidates"] += 1
                    if len(ipv4_candidates) + len(ipv6_candidates) < self.candidate_limit:
                        if outcome.candidate.address_family == 4:
                            ipv4_candidates.append(outcome.candidate)
                        else:
                            ipv6_candidates.append(outcome.candidate)
                else:
                    for reason in outcome.skip_reasons:
                        key = {
                            "outside_radius": "records_outside_radius",
                            "malformed_row": "skipped_malformed_rows",
                            "invalid_ip_range": "skipped_invalid_ip_ranges",
                        }.get(reason, f"skipped_{reason}")
                        counts[key] += 1

        duration = time.perf_counter() - started
        returned_candidate_count = len(ipv4_candidates) + len(ipv6_candidates)
        return DiscoveryResult(
            search_id=actual_search_id,
            latitude=search_latitude,
            longitude=search_longitude,
            search_radius_km=radius,
            dataset_name=dataset.dataset_name,
            dataset_release_identifier=dataset.dataset_release_identifier,
            provenance_status=dataset.provenance_status,
            source_provenance=dataset.provenance(),
            processing_duration_seconds=duration,
            records_examined=counts["records_examined"],
            candidate_records_found=counts["total_candidate_count"],
            total_candidate_count=counts["total_candidate_count"],
            returned_candidate_count=returned_candidate_count,
            candidates_truncated=counts["total_candidate_count"] > returned_candidate_count,
            ipv4_candidates=counts["ipv4_candidates"],
            ipv6_candidates=counts["ipv6_candidates"],
            skipped_missing_coordinates=counts["skipped_missing_coordinates"],
            skipped_invalid_coordinates=counts["skipped_invalid_coordinates"],
            skipped_invalid_ip_ranges=counts["skipped_invalid_ip_ranges"],
            skipped_malformed_rows=counts["skipped_malformed_rows"],
            records_outside_radius=counts["records_outside_radius"],
            candidates_ipv4=tuple(ipv4_candidates),
            candidates_ipv6=tuple(ipv6_candidates),
        )

    def discover_from_spatial_index(
        self,
        index: SpatialIndex,
        latitude: float,
        longitude: float,
        radius_km: float,
        *,
        search_id: Optional[str] = None,
    ) -> DiscoveryResult:
        """Search the SQLite RTree, then apply the canonical Haversine matcher."""
        search_latitude, search_longitude = validate_coordinates(latitude, longitude)
        radius = validate_radius(radius_km, self.max_radius_km)
        actual_search_id = search_id or str(uuid.uuid4())
        dataset = self._load_dataset_identity()
        started = time.perf_counter()
        south, north, longitude_ranges = _radius_search_bounds(
            search_latitude,
            search_longitude,
            radius,
        )

        ipv4_candidates: list[CandidateAssociation] = []
        ipv6_candidates: list[CandidateAssociation] = []
        counts = {
            "records_examined": 0,
            "total_candidate_count": 0,
            "ipv4_candidates": 0,
            "ipv6_candidates": 0,
            "skipped_missing_coordinates": 0,
            "skipped_invalid_coordinates": 0,
            "skipped_invalid_ip_ranges": 0,
            "skipped_malformed_rows": 0,
            "records_outside_radius": 0,
        }

        for record in index.iter_records_in_bounds(
            south,
            north,
            longitude_ranges,
        ):
            counts["records_examined"] += 1
            row = [
                record["ip_start"],
                record["ip_end"],
                record["continent"] or "",
                record["country"] or "",
                record["region"] or "",
                record["city"] or "",
                str(record["latitude"]),
                str(record["longitude"]),
            ]
            outcome = self.matcher.match_row(
                row,
                search_id=actual_search_id,
                search_latitude=search_latitude,
                search_longitude=search_longitude,
                search_radius_km=radius,
                dataset=dataset,
            )
            if outcome.candidate is not None:
                counts["total_candidate_count"] += 1
                if outcome.candidate.address_family == 4:
                    counts["ipv4_candidates"] += 1
                    target = ipv4_candidates
                else:
                    counts["ipv6_candidates"] += 1
                    target = ipv6_candidates
                if len(ipv4_candidates) + len(ipv6_candidates) < self.candidate_limit:
                    target.append(outcome.candidate)
            elif "outside_radius" in outcome.skip_reasons:
                counts["records_outside_radius"] += 1
            else:
                for reason in outcome.skip_reasons:
                    key = {
                        "malformed_row": "skipped_malformed_rows",
                        "invalid_ip_range": "skipped_invalid_ip_ranges",
                    }.get(reason, f"skipped_{reason}")
                    if key in counts:
                        counts[key] += 1

        duration = time.perf_counter() - started
        returned_candidate_count = len(ipv4_candidates) + len(ipv6_candidates)
        return DiscoveryResult(
            search_id=actual_search_id,
            latitude=search_latitude,
            longitude=search_longitude,
            search_radius_km=radius,
            dataset_name=dataset.dataset_name,
            dataset_release_identifier=dataset.dataset_release_identifier,
            provenance_status=dataset.provenance_status,
            source_provenance=dataset.provenance(),
            processing_duration_seconds=duration,
            records_examined=counts["records_examined"],
            candidate_records_found=counts["total_candidate_count"],
            total_candidate_count=counts["total_candidate_count"],
            returned_candidate_count=returned_candidate_count,
            candidates_truncated=counts["total_candidate_count"] > returned_candidate_count,
            ipv4_candidates=counts["ipv4_candidates"],
            ipv6_candidates=counts["ipv6_candidates"],
            skipped_missing_coordinates=counts["skipped_missing_coordinates"],
            skipped_invalid_coordinates=counts["skipped_invalid_coordinates"],
            skipped_invalid_ip_ranges=counts["skipped_invalid_ip_ranges"],
            skipped_malformed_rows=counts["skipped_malformed_rows"],
            records_outside_radius=counts["records_outside_radius"],
            candidates_ipv4=tuple(ipv4_candidates),
            candidates_ipv6=tuple(ipv6_candidates),
        )

    def _load_dataset_identity(self) -> DatasetIdentity:
        if self.manifest_path is None or not self._is_file(self.manifest_path):
            return self._unavailable_dataset_identity()
        try:
            with self.manifest_path.open("r", encoding="utf-8") as manifest_file:
                manifest = json.load(manifest_file)
        except OSError:
            return self._unavailable_dataset_identity()

        release = manifest.get("release_identifier", {})
        source_url = manifest.get("source_url", {})
        checksum = manifest.get("sha256", {})
        license_metadata = manifest.get("license", {})
        verification = manifest.get("verification_status", {})
        manifest_dataset_path = manifest.get("original_file_path")
        provenance_status = self._compare_dataset_paths(manifest_dataset_path)
        return DatasetIdentity(
            dataset_name=manifest["dataset_name"],
            dataset_release_identifier=str(release.get("value", "unknown")),
            source_path=str(self.dataset_path),
            sha256=checksum.get("value"),
            source_url=source_url.get("value"),
            dataset_release_status=release.get("status", "not_recorded"),
            source_url_status=source_url.get("status", "not_recorded"),
            provenance_status=provenance_status,
            local_provenance_status=verification.get(
                "dataset_release_and_source", "not_recorded"
            ),
            license_status=license_metadata.get("status", "not_recorded"),
            attribution_status=license_metadata.get(
                "attribution_status", "not_recorded"
            ),
            checksum_verification_status=verification.get(
                "sha256", checksum.get("status", "not_recorded")
            ),
        )

    def _compare_dataset_paths(self, manifest_dataset_path: object) -> str:
        if not isinstance(manifest_dataset_path, str) or not manifest_dataset_path.strip():
            return "PATH_UNAVAILABLE"

        configured_path = self.dataset_path
        recorded_path = Path(manifest_dataset_path)
        if not recorded_path.is_absolute() and self.manifest_path is not None:
            recorded_path = self.manifest_path.parent / recorded_path
        if not self._is_file(configured_path) or not self._is_file(recorded_path):
            return "PATH_UNAVAILABLE"

        try:
            configured_normalized = os.path.normcase(
                str(configured_path.resolve(strict=False))
            )
            recorded_normalized = os.path.normcase(
                str(recorded_path.resolve(strict=False))
            )
        except (OSError, RuntimeError):
            return "PATH_UNAVAILABLE"
        return (
            "PATH_MATCH"
            if configured_normalized == recorded_normalized
            else "PATH_MISMATCH"
        )

    @staticmethod
    def _is_file(path: Path) -> bool:
        try:
            return path.is_file()
        except OSError:
            return False

    def _unavailable_dataset_identity(self) -> DatasetIdentity:
        return DatasetIdentity(
            dataset_name="Unspecified dataset",
            dataset_release_identifier="Unspecified release",
            source_path=str(self.dataset_path),
            sha256=None,
            source_url=None,
            dataset_release_status="not_recorded",
            source_url_status="not_recorded",
            provenance_status="MANIFEST_UNAVAILABLE",
            local_provenance_status="manifest_unavailable",
            license_status="not_recorded",
            attribution_status="not_recorded",
            checksum_verification_status="not_recorded",
        )


def _radius_search_bounds(
    latitude: float,
    longitude: float,
    radius_km: float,
) -> tuple[float, float, tuple[tuple[float, float], ...]]:
    angular_radius = radius_km / EARTH_RADIUS_KM
    latitude_delta = math.degrees(angular_radius)
    south = max(-90.0, latitude - latitude_delta)
    north = min(90.0, latitude + latitude_delta)

    if south <= -90.0 or north >= 90.0:
        return south, north, ((-180.0, 180.0),)

    longitude_ratio = min(
        1.0,
        math.sin(angular_radius) / math.cos(math.radians(latitude)),
    )
    longitude_delta = math.degrees(math.asin(longitude_ratio))
    west = longitude - longitude_delta
    east = longitude + longitude_delta
    if west < -180.0:
        return south, north, (
            (-180.0, east),
            (west + 360.0, 180.0),
        )
    if east > 180.0:
        return south, north, (
            (-180.0, east - 360.0),
            (west, 180.0),
        )
    return south, north, ((west, east),)
