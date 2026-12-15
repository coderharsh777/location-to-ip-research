# Milestone Achievement — Web Dashboard Integration Audit

**Status:** `WEB_DASHBOARD_INTEGRATION_AUDIT_COMPLETE`

**Scope:** Read-only architecture and integration audit. This document does
not authorize live-source integration or dashboard implementation.

## 1. Existing architecture

The project is a standard-library Python package with a separate geographic
discovery engine.

```text
src/location_ip_research/
├── models/
│   ├── discovery_result.py
│   ├── correlation_evidence.py
│   └── correlation_result.py
└── services/
    ├── discovery_engine.py
    ├── geographic_matcher.py
    ├── distance_calculator.py
    ├── ip_range_processor.py
    └── range_intersection.py
```

`DiscoveryEngine` owns the search workflow. It opens the CSV, streams rows,
delegates one-row matching to `GeographicMatcher`, and retains at most the
configured candidate count. It also loads manifest-based provenance metadata.

Supporting modules are:

- `dataset_validator.py`: bounded-memory structural validation and reporting;
- `benchmark.py`: Python/DuckDB CSV-validation benchmark support;
- `dataset_manifest.json`: dataset identity, checksum, path, license and
  verification metadata;
- `models/discovery_result.py`: immutable discovery input and result types;
- `tests/test_*.py`: unit and synthetic-fixture coverage.

No README file is present at the project root in the current workspace.
Milestone documentation is in `docs/` and `docs/milestone-003/`.

No existing web application or `web/` directory is present.

## 2. Reusable functions

The web backend can reuse the existing discovery engine directly. The
suggested boundary is:

```text
validated HTTP form/API values
  -> DiscoveryEngine.discover(...)
  -> DiscoveryResult.as_dict()
  -> JSON or CSV export response
```

The backend should not call private or filesystem helper methods directly.

### `DiscoveryEngine`

File: [discovery_engine.py](/D:/Projects/location-to-ip-research/src/location_ip_research/services/discovery_engine.py)

```python
class DiscoveryEngine:
    DEFAULT_CANDIDATE_LIMIT = 10_000

    def __init__(
        self,
        dataset_path: Path,
        manifest_path: Optional[Path] = None,
        *,
        max_radius_km: float = DEFAULT_MAX_SEARCH_RADIUS_KM,
        candidate_limit: int = DEFAULT_CANDIDATE_LIMIT,
        matcher: Optional[GeographicMatcher] = None,
    ) -> None: ...

    def discover(
        self,
        latitude: float,
        longitude: float,
        radius_km: float,
        *,
        search_id: Optional[str] = None,
    ) -> DiscoveryResult: ...
```

The constructor validates `candidate_limit` and the maximum radius. It
defaults to a 10,000-candidate retention limit. `discover()` generates a UUID
search ID if none is supplied.

### `GeographicMatcher`

File: [geographic_matcher.py](/D:/Projects/location-to-ip-research/src/location_ip_research/services/geographic_matcher.py)

```python
class GeographicMatcher:
    def match_row(
        self,
        row: Sequence[str],
        *,
        search_id: str,
        search_latitude: float,
        search_longitude: float,
        search_radius_km: float,
        dataset: DatasetIdentity,
    ) -> MatchOutcome: ...
```

This is a lower-level function and does not need to be called directly by the
web route unless tests or a custom backend boundary require it.

### Distance and validation

File: [distance_calculator.py](/D:/Projects/location-to-ip-research/src/location_ip_research/services/distance_calculator.py)

```python
EARTH_RADIUS_KM = 6371.0088
DEFAULT_MAX_SEARCH_RADIUS_KM = 500.0

def validate_max_radius(max_radius_km: float) -> float: ...
def validate_coordinates(latitude: float, longitude: float) -> tuple[float, float]: ...
def validate_radius(
    radius_km: float,
    max_radius_km: float = DEFAULT_MAX_SEARCH_RADIUS_KM,
) -> float: ...
def haversine_distance_km(
    latitude_1: float,
    longitude_1: float,
    latitude_2: float,
    longitude_2: float,
) -> float: ...
```

The web backend should send raw form values into `DiscoveryEngine.discover()`
and convert `ValueError` to a client-visible validation response. It should
not bypass these validators.

### IP range validation

File: [ip_range_processor.py](/D:/Projects/location-to-ip-research/src/location_ip_research/services/ip_range_processor.py)

```python
@dataclass(frozen=True)
class ValidatedIPRange:
    original_start: str
    original_end: str
    address_family: int

def validate_ip_range(
    start_text: str,
    end_text: str,
) -> ValidatedIPRange: ...
```

This function is already used internally by `GeographicMatcher`. The web
backend should reuse this service rather than duplicating IP parsing.

### Result types

File: [discovery_result.py](/D:/Projects/location-to-ip-research/src/location_ip_research/models/discovery_result.py)

```python
@dataclass(frozen=True)
class DatasetIdentity: ...

@dataclass(frozen=True)
class CandidateAssociation:
    result_label: str = "CANDIDATE_GEOGRAPHIC_ASSOCIATION"

    def as_dict(self) -> dict[str, Any]: ...

@dataclass(frozen=True)
class DiscoveryResult:
    def as_dict() -> dict[str, Any]: ...
```

`DiscoveryResult.as_dict()` is the reusable output contract. It contains the
search parameters, family totals, truncation information, candidate arrays,
dataset provenance, skip counts, processing duration, and
`geographic_accuracy_verified=False`.

## 3. Dataset loading and search behavior

The current loader:

1. converts `dataset_path` and optional `manifest_path` to `Path`;
2. opens the headerless CSV with `encoding="utf-8-sig"` and `newline=""`;
3. reads each row incrementally with `csv.reader(..., strict=True)`;
4. validates each IP range and record coordinates;
5. calculates Haversine distance;
6. retains matching IPv4 and IPv6 candidates separately;
7. counts every match even after the global retention limit is reached.

The engine does not expand IP ranges and does not load the full CSV into
Python memory.

Coordinates are supplied as `latitude`, `longitude`, and `radius_km` to
`DiscoveryEngine.discover()`. Coordinates must be finite and within latitude
`[-90, 90]` and longitude `[-180, 180]`. The default maximum radius is
500 km. The radius must be finite and positive and cannot exceed the configured
maximum.

The Haversine formula uses a mean Earth radius of `6371.0088 km`. A match is
distance `<= radius`.

IPv4 and IPv6 matches are returned in separate tuples:
`candidates_ipv4` and `candidates_ipv6`. They are serialized as
`candidates.ipv4` and `candidates.ipv6`.

## 4. Result limits, truncation and errors

The candidate limit is global across both address families. It is not a
per-family limit.

Verified behavior:

- IPv4 records found earlier can consume the shared limit;
- family totals are counts of all matches found;
- `returned_candidate_count` counts retained records only;
- `candidates_truncated` is true when total matches exceed retained matches;
- truncated arrays must not be presented as exhaustive.

Error behavior is:

- invalid coordinates/radius: `ValueError`;
- missing manifest: manifest status becomes `MANIFEST_UNAVAILABLE`;
- missing dataset: path status becomes `PATH_UNAVAILABLE`;
- malformed CSV rows: skip counters and row outcome;
- missing or invalid coordinates: separate skip counters;
- invalid IP ranges: separate skip counters;
- file open, read, CSV, and JSON parse behavior is surfaced by existing
  exception or status handling rather than turned into a successful empty
  result.

The web layer must map these cases to its HTTP or UI error model without
converting missing evidence into success.

## 5. Manifest usage

The engine loads `dataset_manifest.json` only when both the manifest and
configured dataset paths exist. It reads:

- `dataset_name`;
- `release_identifier`;
- `original_file_path`;
- `sha256`;
- `source_url`;
- `license`;
- `verification_status`.

The path comparison is a status only:

- `PATH_MATCH`;
- `PATH_MISMATCH`;
- `PATH_UNAVAILABLE`;
- `MANIFEST_UNAVAILABLE`.

It does not recalculate the SHA-256. It does not independently verify dataset
authenticity or geographic accuracy. The web UI must copy these provenance
limitations and not describe `PATH_MATCH` as dataset authenticity.

## 6. Testing status

An actual full unit-test run was executed for this audit:

```text
Ran 73 tests
OK
```

Verified test coverage includes:

- coordinate, radius and boolean-input validation;
- Haversine behavior;
- IPv4/IPv6 range validation;
- geographic matching;
- discovery streaming and family separation;
- candidate limits and truncation;
- manifest path status;
- serialized evidence and geographic-accuracy status;
- Milestone 003 evidence and range-intersection behavior.

No dedicated web tests exist. No web application is currently present.

## 7. Technology assessment

### FastAPI

FastAPI is suitable for a future typed JSON API and is already discoverable in
the environment.

Verified package metadata:

```text
fastapi 0.137.1
uvicorn 0.49.0
starlette 1.3.1
pydantic 1.6.2
pydantic-settings 2.14.1
```

A direct FastAPI import currently fails because FastAPI 0.137.1 expects a
Pydantic API not provided by Pydantic 1.6.2. The existing global environment
also has Pydantic-settings mismatch risks. Therefore:

- FastAPI is suitable in design;
- it is not currently import-compatible;
- no dependency installation or upgrades were performed;
- a future isolated environment and compatibility lock must be required before
  web implementation.

### Minimum future dependencies

For a minimal dashboard after a separate approved implementation phase:

- FastAPI;
- a compatible Pydantic version selected from a tested lock;
- Uvicorn;
- Python standard library for CSV, JSON, ZIP/export, IP and range logic.

A frontend framework is not necessary. Vanilla HTML, CSS and JavaScript can
consume JSON. Jinja templates could be used but are optional. Interactive map
support may require a local or separately licensed JavaScript asset.

Flask and Jinja are also present, but FastAPI better matches typed response
models and the project's proposed JSON boundary.

## 8. Proposed web application structure

The following structure is recommended for future implementation only:

```text
web/
    backend/
        app.py
        schemas.py
        services.py
    frontend/
        index.html
        app.js
        styles.css
    static/
    templates/
    README.md
```

The backend service wrapper should instantiate `DiscoveryEngine` once with
explicit paths and configuration, and expose it through an application
route/controller. It should not reimplement discovery logic.

A compatible future API shape is:

```text
POST /api/geographic-discovery
{
  "latitude": 23.0225,
  "longitude": 72.5714,
  "radius_km": 5,
  "address_family": "both",
  "candidate_limit": 10000
}
```

The address-family filter is a future presentation/API choice. The existing
engine always calculates and separates both families; the backend can filter
the serialized result for `ipv4`, `ipv6`, or `both` without changing the core
engine.

CSV export should be generated only from returned retained candidates.
It must identify truncation and must not represent the export as complete
coverage.

## 9. Dataset performance strategy

### Existing streaming engine

Advantages:

- bounded retained-memory use;
- no index build;
- same-family IPv4/IPv6 handling;
- already implemented and tested;
- manifest/truncation/error behavior is preserved;
- no additional package or database is required.

Costs:

- searches still read all 7.786 million records;
- startup is simple, but per-search latency can be substantial;
- repeated user searches repeat full sequential scans.

The existing full dataset is 692,751,220 bytes. The main CSV is excluded from
Git and remains local.

### SQLite geographic index

Advantages:

- faster repeated searches;
- persistent local index;
- can store IPv4/IPv6 integer ranges and geographic metadata;
- no external service.

Costs:

- requires build time and disk space;
- requires range-index or interval-query design;
- must preserve checksum/release identity and reproducibility;
- database may duplicate or derive a large data footprint;
- index build and index freshness require audit controls;
- it is outside the current implementation scope.

### Other approaches

In-memory loading or pandas-based lookup may be faster after startup but loads
the full dataset or substantial derived structures. It would increase memory
use and contradict the bounded-streaming implementation. An in-process spatial
index may improve speed but requires testing and a new reproducible build
pipeline.

### Recommendation

For initial dashboard development, reuse `DiscoveryEngine` and the 692 MB local
CSV. This is the only approach grounded in the actual implemented code and
requires no unapproved index, package or dataset copy.

SQLite should be a separate Phase 2-style performance proposal only after
baseline dashboard searches measure unacceptable latency. It should then be
built as a local derived artifact, with dataset checksum, release, family,
range semantics, and rebuild provenance recorded.

## 10. Dashboard requirements

The future dashboard must:

- accept latitude and longitude;
- accept a positive search radius within the configured 500 km default;
- offer IPv4, IPv6, or both;
- execute a search without contacting external sources;
- display candidate ranges and distance;
- display geographic labels and dataset provenance;
- display processing and family/candidate totals;
- show `candidates_truncated` and incomplete coverage;
- export retained results to CSV;
- support an interactive map without presenting point matches as verified
  device locations.

Every candidate and exported row must preserve
`CANDIDATE_GEOGRAPHIC_ASSOCIATION`. The dashboard must retain
`geographic_accuracy_verified=false` and evidence limitations in API/UI
output.

## 11. Security and research restrictions

The future local server must bind to `127.0.0.1` by default. It must not
accept arbitrary shell commands or URLs. It must not use network imports or
create sockets to candidate start/end addresses.

It must not:

- scan or probe candidate IP addresses;
- query RDAP or BGP sources;
- integrate SpiderFoot;
- add external data APIs;
- modify the existing discovery engine or milestone models;
- stage or upload the large DB-IP CSV;
- change `.gitignore`;
- add public exposure or authentication-free remote access.

No external-source integration is authorized by this audit.

## 12. Development sequence

1. Create an isolated Python environment and resolve FastAPI/Pydantic/Uvicorn
   compatibility.
2. Add a thin web backend wrapper around `DiscoveryEngine`.
3. Add request schemas for latitude, longitude, radius and family selection.
4. Add unit tests for route validation and error mapping.
5. Add a small vanilla frontend for search and JSON result display.
6. Add candidate family summaries, provenance, truncation and limitations.
7. Add CSV export from the retained candidate result only.
8. Add an interactive map using local or separately vetted assets.
9. Measure latency and memory against repeated local searches.
10. Consider SQLite indexing only after a performance baseline and an explicit
    approved implementation design.
11. Re-run the existing 73-test suite after any future approved code change.

This sequence requires implementation approval. It is not dashboard work
authorization.

## 13. Risks and unresolved questions

- FastAPI/Pydantic versions are incompatible in the current global environment.
- No README or web scaffold exists.
- Full-file searches may be slow for repeated dashboard use.
- Candidate retention can omit data due to the shared limit.
- A 692 MB local dataset is required but is excluded from Git.
- Manifest checksum and release provenance are not independently recomputed
  or verified by the discovery engine.
- CSV export or map display could overstate geographic accuracy.
- No local data index exists.
- SQLite disk size and rebuild strategy are unknown.
- Interactive map library licenses and offline assets remain to be selected.
- External RDAP/BGP integrations remain blocked.
- The future server must remain local and must not expose candidate scanning.

## Final status

`WEB_DASHBOARD_INTEGRATION_AUDIT_COMPLETE`
