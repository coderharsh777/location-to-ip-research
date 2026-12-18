# Local geographic discovery dashboard

The browser dashboard and FastAPI backend provide a local interface over the
existing `DiscoveryEngine` and read-only SQLite spatial index. Coordinate
discovery bounds candidates with the index's geographic RTree, then applies
the existing Haversine matcher; the frontend does not implement a second
matching or IP-range parser.

## Dashboard

Open `http://127.0.0.1:8000/` after starting the local server. The Leaflet map
fills the viewport. Choose **Search** to open the compact coordinate/radius
panel, then choose **Start discovery**. A failed later search leaves the last
successful result visible. The top bar shows actual retained IPv4/IPv6 counts,
request state, and dataset provenance status.

### Interactive map

The map uses locally served Leaflet **1.9.4** assets from
`web/frontend/vendor/leaflet/`, under Leaflet's BSD 2-Clause license (see the
bundled `LICENSE`). It is served by the existing `/static` mount; no CDN,
remote font, tile provider, or runtime external map request is used. Worldwide
country land and boundaries are loaded from the local 177-feature Natural Earth
asset `web/frontend/data/ne_110m_admin_0_countries.geojson`; the default view
shows the world at `[0, 0]`, zoom 1. Pakistan remains available in the country
filter and in the original coordinate-search workflow. The map continues to
work offline once served by the local app.

The boundary asset is derived from Natural Earth Vector v5.1.2, 1:110m
Admin-0 Countries
([source file](https://github.com/nvkelso/natural-earth-vector/blob/v5.1.2/geojson/ne_110m_admin_0_countries.geojson)).
The full local collection retains generalized country outlines, names, and
ISO-2 codes. Natural Earth's
[terms of use](https://www.naturalearthdata.com/about/terms-of-use/) place its
map data in the public domain; no attribution is required. The map identifies
Natural Earth in Leaflet's attribution control. The 1:110m outlines are generalized and are not high-resolution legal
boundaries. No reliable local provincial boundary asset is present in the
project, so internal province lines and labels are intentionally not drawn.
No provincial geometry is fabricated.

Leaflet drag, touch, wheel, and zoom controls navigate the map. The map
container is fixed to the viewport and calls `invalidateSize()` on resize and
when the search/details panels change.

Detailed IP markers use only actual DB-IP record coordinates returned by the
read-only SQLite index; invalid coordinates are omitted. Markers are fixed
2.2 CSS-pixel dots, and co-located records share a safe, paginated popup. At
low zoom, country summaries shade the Natural Earth country polygons; grid
cell centers are not plotted as IP points. The cyan/blue and purple styles
distinguish IPv4 and IPv6. When Pakistan is selected, detailed dots outside
the bundled Pakistan geometry are omitted. Family and country filters update
the map query and visible results.

### Dataset attribution and provenance

The dashboard displays the persistent footer link **IP Geolocation by DB-IP**
to [https://db-ip.com](https://db-ip.com). It is fixed and styled for desktop
and mobile layouts. The link is navigated only when a user selects it; the
dashboard does not load external tiles or other content from DB-IP.

DB-IP states that its Lite dataset is provided under the
[Creative Commons Attribution 4.0 International license](https://creativecommons.org/licenses/by/4.0/)
and requires attribution when its data is used in a web application. The
dashboard footer implements that attribution. This does not authenticate the
teacher's original download history or establish license coverage for this
specific local CSV.

The student received the local CSV directly from their professor/teacher.
DB-IP is identified as the original publisher from the dataset information,
but the teacher's original download history is unverified. The manifest
describes the October 2026 release as inferred from the local filename. The
recorded SHA-256 is verified against the recorded baseline; this byte-integrity
check does not verify the original download history or release. See
[Dataset validation](../docs/DATASET_VALIDATION.md) and the
[DB-IP attribution and provenance note](../docs/db-ip-attribution-and-provenance.md).

The GEO/INTEL top bar reports READY, SEARCHING, COMPLETED, or ERROR and the
total/IPv4/IPv6 counts from the API result. Reset view returns to the worldwide
overview. Marker layers are reused across refreshed results and stale markers
are removed. Satellite imagery is unavailable by default: no authorized
provider or tile URL is configured. A provider URL and attribution must both
be explicitly configured in `mapConfig` before the optional layer can request
tiles; do not add credentials to client-side code.

Selecting a marker opens the candidate details panel on the right on desktop
and as a bottom sheet on mobile. Click the dataset/provenance status to inspect
the response's source, release, manifest status, checksum, license, and
attribution fields. The panel closes with its close button, Escape, or an
empty-map click.

Candidate coordinates are approximate dataset associations, not verified
locations of devices, subscribers, or network endpoints. The map plots only
retained candidates; when the response is truncated, it remains a non-
exhaustive subset. The DB-IP attribution hyperlink is not requested during
normal map use. Browser verification confirmed that loading and exercising the
local map made no external requests; the map itself does not require external
network access.

### Export CSV

After a successful search with retained candidates, choose **Export CSV** in
the top bar. The browser downloads UTF-8 CSV rows from the current successful
response; it does not run another search. The export includes all retained
IPv4 and IPv6 candidates, regardless of active map filters. The button remains
disabled before a successful search and when no candidates were retained.

When results are truncated, the dashboard warns that the file contains only
retained candidates and is not exhaustive. Dataset-derived text is CSV-quoted
and spreadsheet formula-leading values are neutralized. The stable columns
include search and dataset metadata plus the actual candidate address, location,
distance, matching, granularity, evidence-limitations, and classification
fields. It includes source provenance and an explicitly labeled report-
generation timestamp (not a search-observation timestamp). Geographic
confidence is marked `not_assessed`; no confidence score is inferred from
approximate DB-IP coordinates. The export retains the engine's candidate
classification and `geographic_accuracy_verified` value; it does not claim
that ranges identify devices or subscribers.

### Candidate range management

After a coordinate search, choose **Ranges** to manage the returned candidate
records. The table keeps each original IPv4 or IPv6 start/end range intact and
shows its country, region, city, DB-IP coordinates, search distance, record
count, and pinned-registry IP classification. Country, address-family, and
classification filters and page-based selection operate only on the retained
search response; the browser does not load all indexed database records.
Classification uses the existing inclusive range classifier and preserves
mixed/uncertain results. If the classification service is unavailable, every
candidate remains listed as unclassified and its security status is marked
not assessed.

Choose **Export selected ranges** to export only selected rows. The UTF-8 CSV
reuses the existing CSV escaping and formula-injection protection, includes
classification, authorization status, source, UTC report-generation time, and
geographic/security limitations. Coordinates are approximate IP associations,
not physical-device locations. Large ranges remain ranges; no individual
addresses are enumerated.

The candidate manager does not create scan targets or invoke Nmap.
`authorization_to_scan` remains `not_assessed`; global routability is not
permission. Existing Nmap controls remain separate and continue to require a
single exact allowlisted IP and explicit authorization.

## Search and worldwide map

The top navigation switches between **SEARCH** and **WORLDWIDE**. Worldwide
mode is the default and uses the existing bounded database queries. Its
always-visible family/country filter starts at all countries; Pakistan and
other indexed country codes remain selectable. Search mode keeps the original
`/api/geographic-discovery` workflow and defaults its candidate filter to
`PK`. The low-zoom country-summary layer is not an IP-point export; worldwide
CSV export remains disabled until a result set is explicitly selected.
A missing `data/dbip-worldwide.sqlite3` index produces an explicit unavailable
state rather than a dataset scan.

The world map uses the local Natural Earth country collection at all zoom
levels. Low zoom uses per-country counts; at zoom 9 and above, bounded
individual DB-IP records are loaded from the existing read-only index. These
detailed markers use the records' stored latitude and longitude; no grid
centers, jitter, or generated points are used. Pakistan-filtered points are
checked against its local country geometry. The existing SQLite index is
reused without rebuilding or modifying it.

Build the derived index with:

```powershell
$env:PYTHONPATH='src'
& '.\.venv-web\Scripts\python.exe' -m location_ip_research.services.spatial_index
```

The original CSV remains authoritative. The generated SQLite index is derived
data and is ignored by Git.

## Endpoints

- `GET /api/health` returns `{"status":"ok"}` when the API process responds.
  It does not check or claim that the dataset is ready.
- `POST /api/geographic-discovery` accepts geographic coordinates and a
  positive radius in kilometers. The engine's maximum radius is 500 km and
  its default candidate limit remains in effect. It queries the existing
  read-only spatial index rather than streaming the source CSV. Its
  `records_examined` count is the number of records in the conservative
  geographic bounding box; records outside the exact Haversine radius are
  excluded from candidates. Rows that were never inserted into the derived
  index cannot contribute to its skip counters. An unavailable index returns
  HTTP 503; this endpoint never builds or modifies the index.
- `GET /api/worldwide/aggregates` accepts `west`, `south`, `east`, `north`,
  `zoom`, optional `family` and `country`, and a limit up to 500. It returns
  zoom-dependent geographic grid aggregates.
- `GET /api/worldwide/records` accepts the same bounding-box and family inputs
  plus optional `country`, `limit`, and `offset`, each bounded. It returns
  source CSV fields for individual geographic associations.
- `GET /api/worldwide/countries` returns the country values available in the
  derived index for the worldwide country selector.
- `GET /api/worldwide/country-summaries` returns read-only per-country record
  counts for the low-zoom polygon layer.
- `POST /api/classification/range` accepts `ip_start` and `ip_end` and returns
  read-only classifications for inclusive IPv4 or IPv6 ranges. It checks every
  overlapping special-purpose prefix, reports mixed ranges, and identifies the
  pinned IANA registry snapshot (`IPv4 2026-12-08`, `IPv6 2025-10-09`).
- `POST /api/classification/ranges` classifies an ordered batch of 1–10,000
  supplied ranges using the same read-only classifier. Each result echoes its
  `record_index`; invalid input rejects the batch rather than silently dropping
  a candidate. It performs no network activity.
- `GET /api/intelligence/nmap/status` reports local Nmap configuration.
  `POST /api/intelligence/nmap/scans` runs the fixed conservative profile only
  for one exact allowlisted IP after explicit authorization confirmation. A
  completed scan response also includes `camera_identifications`, classified
  only from that scan's service metadata; no follow-up scan is run. Each
  classification includes a read-only exact-IP DB-IP range association and
  separate IP classification. The physical `camera_location` remains
  unestablished; DB-IP coordinates are approximate IP associations, not device
  location. There is no separate lookup endpoint.
- `GET /api/intelligence/spiderfoot/status` reports local SpiderFoot
  configuration without contacting its service.
  `POST /api/intelligence/spiderfoot/investigations` submits one explicitly
  selected, reviewed module to the local SpiderFoot 4.0 service.
  `GET /api/intelligence/spiderfoot/investigations/{scan_id}` returns status
  and findings only for investigations started by this server process.

Both tools are disabled by default. Configure their `*_ENABLED` flags and
exact-target `*_ALLOWED_TARGETS` environment variables before starting the
backend. See [OPTIONAL_TOOL_INTEGRATION.md](../docs/OPTIONAL_TOOL_INTEGRATION.md)
for the fixed Nmap profile, SpiderFoot interface/module review, and limitations.

IP classification is not a scan authorization check. A globally routable
classification does not establish reachability, ownership, or permission to
scan; this endpoint performs no network activity. For mixed or registry-
indeterminate ranges, `globally_routable` is `null`;
`contains_globally_routable_addresses` separately reports whether any part of
the range is classified as globally routable.

The Camera Identification panel can export a CSV from the last completed
authorized Nmap response. It includes camera and IP classifications, geographic
association, source, scan timestamp, confidence reasons, and limitations; the
existing discovery CSV export remains unchanged. Exact-IP lookup streams the
matching address-family rows from the existing SQLite database in read-only
mode. Since its schema has no numeric IP-range index, lookup time is
proportional to the number of indexed rows in that family. No database schema
or contents are changed.

Example request:

```json
{
  "latitude": 24.8607,
  "longitude": 67.0011,
  "radius_km": 5
}
```

The response follows `DiscoveryResult.as_dict()`. IPv4 and IPv6 totals remain
separate, and retained candidates are in `candidates.ipv4` and
`candidates.ipv6`. It also includes processing and skip counters, truncation
fields, dataset provenance, candidate evidence limitations, and
`geographic_accuracy_verified: false`. Validation failures return HTTP 422,
an unavailable spatial index returns HTTP 503, and unexpected processing
failures return a safe HTTP 500 response.

## Run locally

From the project root in PowerShell, activate `.venv-web` and start the server:

```powershell
Set-Location 'D:\Project\location-to-ip-research'
& '.\.venv-web\Scripts\Activate.ps1'
python -m uvicorn web.backend.app:app --host 127.0.0.1 --port 8000
```

The API is bound to the loopback interface only. Do not change the host to
`0.0.0.0` or expose this development service publicly.

## Run web tests

In another PowerShell terminal:

```powershell
Set-Location 'D:\Project\location-to-ip-research'
& '.\.venv-web\Scripts\Activate.ps1'
python -m unittest discover -s tests/web -p 'test_*.py'
```

The tests use the small synthetic CSV fixture in `tests/fixtures/` and do not
contact or probe candidate IP addresses. `httpx2` is pinned in
`requirements-web.txt` because Starlette's FastAPI `TestClient` requires it
for in-process HTTP endpoint tests.

Run map and CSV serialization tests with Node's built-in test runner (no extra
package is required):

```powershell
node --test tests/web/test_map_view.cjs tests/web/test_csv_export.cjs
```

Run the existing regression suite separately with the normal project Python:

```powershell
python -m unittest discover -s tests -p 'test_*.py'
```

## Local data files and interpretation

Place the dataset at
`data/dbip-city-lite-2026-10.csv` and the manifest at
`dataset_manifest.json`, both relative to the project root. The API reports
the manifest status returned by the discovery engine. Missing manifest
metadata does not become verified provenance. Coordinate discovery uses the
existing SQLite index, so it can still return indexed results if the original
CSV is unavailable; provenance then reports the source path as unavailable.
An unavailable spatial index produces HTTP 503 rather than an empty success.

Returned ranges are **candidate geographic associations** based on approximate
database coordinates. They are not verified locations of devices, users, or
subscribers. When `candidates_truncated` is true, the returned arrays are
limited and must not be treated as exhaustive.

The geographic discovery and map endpoints make no candidate-address
connections. The separately configured Nmap and SpiderFoot endpoints can
perform network activity only after explicit user initiation; they are
disabled by default and do not consume DB-IP ranges.

The local dashboard does not authenticate dataset provenance, verify the
accuracy of the dataset coordinates, or prove that a subscriber or device is
physically present at a returned location. Truncated results are not
exhaustive. Nmap or SpiderFoot findings are not physical-location proof.

Camera identification labels are potential classifications, not confirmed
devices. Confidence is high for explicit camera/recorder text or a recognized
manufacturer with ONVIF evidence; medium for ONVIF alone or a manufacturer with
RTSP/MJPEG; and low for RTSP alone, generic web-server evidence, or insufficient
metadata. The existing spatial index does not provide
an exact IP-to-range lookup, so the camera panel reports its DB-IP geographic
association as unresolved rather than guessing. No credentials, authentication
requests, video streams, snapshots, or extra scans are used.
