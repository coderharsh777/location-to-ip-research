"""Project-local configuration and thin discovery-engine adapter."""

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

DATASET_PATH = PROJECT_ROOT / "data" / "dbip-city-lite-2026-10.csv"
MANIFEST_PATH = PROJECT_ROOT / "dataset_manifest.json"

_ENGINE = DiscoveryEngine(
    dataset_path=DATASET_PATH,
    manifest_path=MANIFEST_PATH,
    max_radius_km=DEFAULT_MAX_SEARCH_RADIUS_KM,
    candidate_limit=DiscoveryEngine.DEFAULT_CANDIDATE_LIMIT,
)


def get_discovery_engine() -> DiscoveryEngine:
    """Return the process-wide engine instance."""
    return _ENGINE


def run_geographic_discovery(
    engine: DiscoveryEngine,
    latitude: float,
    longitude: float,
    radius_km: float,
) -> dict[str, Any]:
    """Invoke the engine and preserve its canonical serialization."""
    return engine.discover(latitude, longitude, radius_km).as_dict()
