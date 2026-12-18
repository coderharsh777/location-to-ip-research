"""Project-local configuration and thin discovery-engine adapter."""

import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = PROJECT_ROOT / "src"

# The core package uses a src/ layout and has no install manifest.
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from location_ip_research.services.discovery_engine import DiscoveryEngine
from location_ip_research.services.distance_calculator import (
    DEFAULT_MAX_SEARCH_RADIUS_KM,
)
from location_ip_research.services.spatial_index import SpatialIndex

DATASET_PATH = PROJECT_ROOT / "data" / "dbip-city-lite-2026-10.csv"
MANIFEST_PATH = PROJECT_ROOT / "dataset_manifest.json"
WORLDWIDE_INDEX_PATH = PROJECT_ROOT / "data" / "dbip-worldwide.sqlite3"

_ENGINE = DiscoveryEngine(
    dataset_path=DATASET_PATH,
    manifest_path=MANIFEST_PATH,
    max_radius_km=DEFAULT_MAX_SEARCH_RADIUS_KM,
    candidate_limit=DiscoveryEngine.DEFAULT_CANDIDATE_LIMIT,
)
_WORLDWIDE_INDEX = SpatialIndex(
    index_path=WORLDWIDE_INDEX_PATH,
    dataset_path=DATASET_PATH,
    manifest_path=MANIFEST_PATH,
)


def get_discovery_engine() -> DiscoveryEngine:
    """Return the process-wide engine instance."""
    return _ENGINE


def get_worldwide_index() -> SpatialIndex:
    return _WORLDWIDE_INDEX


def get_dataset_record_count(manifest_path: Path = MANIFEST_PATH) -> int | None:
    """Return a fully validated source-record count when the manifest provides one."""
    if not manifest_path.is_file():
        return None
    with manifest_path.open("r", encoding="utf-8") as manifest_file:
        manifest = json.load(manifest_file)
    verification = manifest.get("verification_status")
    if not isinstance(verification, dict):
        return None
    validation = verification.get("full_streaming_validation")
    if not isinstance(validation, dict) or validation.get("status") != "completed":
        return None
    records_read = validation.get("records_read")
    valid_records = validation.get("valid_records")
    if (
        isinstance(records_read, int)
        and not isinstance(records_read, bool)
        and records_read >= 0
        and valid_records == records_read
    ):
        return records_read
    return None


def run_geographic_discovery(
    engine: DiscoveryEngine,
    index: SpatialIndex,
    latitude: float,
    longitude: float,
    radius_km: float,
) -> dict[str, Any]:
    """Search the read-only SQLite index and preserve canonical serialization."""
    return engine.discover_from_spatial_index(
        index,
        latitude,
        longitude,
        radius_km,
    ).as_dict()
