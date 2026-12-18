# Worldwide Explorer Implementation Report

## Existing architecture

The application remains a local FastAPI service with a streaming
`DiscoveryEngine`, a full-screen Leaflet frontend, and the existing
`POST /api/geographic-discovery` contract. The 660.7 MiB headerless DB-IP CSV
has 7,786,864 validated records in the existing manifest report: 3,620,434 IPv4
and 4,166,430 IPv6.

## Dual-mode architecture

- SEARCH mode retains the existing coordinate/radius search, radius circle,
  result truncation metadata, family/country filters, candidate details, and
  CSV export.
- WORLDWIDE mode adds a separate mode selector and uses bounded viewport APIs.
  Aggregate mode uses zoom-dependent grid cells. Detailed mode is activated at
  zoom 9 and requests at most 500 individual source records.
- Search and worldwide map markers use separate Leaflet feature layers.
- Viewport requests are debounced for 350 ms and protected by a request serial.
- Worldwide export is disabled because aggregates and viewport queries are not
  a complete or explicit selected export.

## Spatial index

`src/location_ip_research/services/spatial_index.py` streams the source CSV once
during index construction and writes a derived SQLite database. The database
contains:

- `geographic_records`: exact source range, family, labels, and coordinates.
- `geographic_rtree`: SQLite R*Tree coordinates for bounded viewport lookup.
- `geographic_aggregates`: zoom-independent source grid aggregates for six
  supported grid sizes.
- `metadata`: schema and source identity.

The original CSV is not expanded by IP address and is never replaced. The
index is stored at `data/dbip-worldwide.sqlite3`, outside source control and
ignored by Git. It can be rebuilt from the original CSV and manifest.

The builder:

- Streams the CSV in bounded memory.
- Preserves source row numbers and exact IP range endpoints.
- Uses SQLite uniqueness for exact duplicate range/coordinate records.
- Omits malformed, invalid, and missing-coordinate records.
- Counts IPv4/IPv6 separately.
- Writes the R*Tree and aggregate tables in a temporary database before
  replacing the derived index.

## API

- `GET /api/worldwide/aggregates`
- `GET /api/worldwide/records`

Both validate bounding boxes, address family, limits, and offsets. Aggregate
queries validate zoom and reject unsupported families or result limits.
Record queries return at most 500 records, use R*Tree bounding lookup, and
return an explicit total and truncation state. Invalid indexes return HTTP
503; invalid input returns HTTP 422. JSON responses omit local filesystem
paths.

The existing `GET /api/health` and
`POST /api/geographic-discovery` contracts are unchanged.

## Dataset integrity

No source CSV modification was performed. The existing manifest remains the
provenance record. A synthetic fixture build indexed 4 valid records: 3 IPv4
and 1 IPv6, matching the fixture. The fixture build reported 4 invalid or
omitted fixture rows and 49,152 bytes of disk usage.

The full 7,786,864-record production index was not built during browser
verification. This avoids an unrequested full 660 MiB processing run and
keeps the production index clearly unavailable until the operator invokes the
documented builder.

## Test results

- Baseline: 73 Python tests passed; 15 Node tests passed.
- Targeted after implementation: 19 Python backend/index tests passed.
- Node map/CSV: 15 tests passed.
- JavaScript syntax checks passed.
- Browser fixture Search completed with 3 candidates (2 IPv4, 1 IPv6).
- Browser mode switching, full-viewport geometry, mobile 375×812 geometry,
  no page overflow, Escape close, and unavailable-index state passed.
- Browser aggregate/detail branches were API-tested with a synthetic index;
  the index was not retained.

## Performance measurements

The synthetic 8-row fixture index build measured:

- Duration: approximately 27 ms.
- Disk size: 49,152 bytes.
- Peak traced Python memory: approximately 64 KB.

No full-production index build, Karachi search benchmark, or large-dataset
viewport benchmark was claimed. Repeated full-CSV scans were not used for
browser or benchmark testing.

## Remaining limitations

- A full derived production index must be built explicitly.
- Worldwide aggregate quality is based on source coordinates and is not
  physical-location verification.
- High-level aggregates do not export data; users must use bounded individual
  record queries or a future explicit selection/export workflow.
- Search mode retains the existing candidate limit and truncation behavior.
- Satellite imagery remains unavailable until an authorized provider is
  configured.

## Changed and created files

- `.gitignore`
- `docs/web-dashboard-productionization-report.md`
- `src/location_ip_research/services/spatial_index.py`
- `tests/test_spatial_index.py`
- `tests/web/test_map_view.cjs`
- `web/backend/app.py`
- `web/backend/schemas.py`
- `web/backend/services.py`
- `web/frontend/index.html`
- `web/frontend/styles.css`
- `web/frontend/app.js`
- `web/frontend/map-view.js`
- `web/README.md`
- `docs/worldwide-explorer-implementation-report.md`
- `tests/web/test_dashboard_routes.py`

## Startup

```powershell
Set-Location 'D:\Projects\location-to-ip-research'
& '.\.venv-web\Scripts\Activate.ps1'
python -m uvicorn web.backend.app:app --host 127.0.0.1 --port 8000
```

Build the optional index:

```powershell
$env:PYTHONPATH='src'
& '.\.venv-web\Scripts\python.exe' -m location_ip_research.services.spatial_index
```
