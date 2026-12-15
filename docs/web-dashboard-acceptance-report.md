# Web Dashboard End-to-End Acceptance Report

## Status

`WEB_DASHBOARD_ACCEPTANCE_PASSED`

Audit performed on 2026-12-15. The dashboard was run against the actual local
DB-IP CSV, and three 5 km searches were completed through the browser. A
narrow-screen overflow found during acceptance was corrected with a
single-column minimum-width rule in `web/frontend/styles.css`.

## Environment and dataset integrity

- OS: Windows.
- Normal Python: **3.11.9**.
- Dashboard Python: `.venv-web`, **3.11.9**.
- Dashboard packages: FastAPI **0.168.0**, Pydantic **2.14.4**, Starlette
  **1.10.0**, Uvicorn **0.56.0**.
- Uvicorn was started with `--host 127.0.0.1 --port 8765`. The observed
  listener address was `127.0.0.1`; it was stopped after browser testing.

Before any real-data search, the CSV was present, measured, hashed, and
compared with the readable manifest:

| Item | Result |
| --- | --- |
| CSV | `data/dbip-city-lite-2026-10.csv` |
| Size | 692,751,220 bytes |
| CSV SHA-256 | `28f4b1e7ddcf8d88768383d6b3140b4eac726b27448d1eb94a99a97637352711` |
| Manifest SHA-256 value | `28f4b1e7ddcf8d88768383d6b3140b4eac726b27448d1eb94a99a97637352711` |
| Hash comparison | Exact match |
| Manifest file SHA-256 | `7fd5c400cf12a3d8de62a66a0a52224234ce51c91f61a3c7a400a024a097eb98` |
| Manifest release identifier | `2026-10` (recorded as inferred from local filename) |

The CSV hash matches the manifest and the previous integrity records in the
environment, backend, and data inventory reports. The manifest's recorded
original file path does not exist in this workspace; accordingly, the engine
returned `PATH_UNAVAILABLE` for all three searches. The matching checksum does
not establish dataset authenticity or geographic accuracy. The CSV remained
excluded by `.gitignore`, and post-search hashes remained unchanged.

## End-to-end request flow

1. The browser requests `/` and receives the dashboard HTML. It then loads
   `/static/styles.css`, local Leaflet CSS/JavaScript, and the local
   CSV/map/application scripts. The page checks `/api/health`.
2. On submission, the browser sends `latitude`, `longitude`, and `radius_km`
   as JSON to `POST /api/geographic-discovery`.
3. FastAPI validates the strict numeric request and injects the configured
   `DiscoveryEngine`. The adapter calls `discover(...)` without duplicating
   matching or IP-range logic.
4. The engine validates the coordinates and radius, reads manifest metadata,
   streams the CSV with `csv.reader`, validates IP ranges and dataset
   coordinates, calculates Haversine distance, counts all matches, and
   retains up to its configured 10,000 candidates. It serializes
   `DiscoveryResult.as_dict()` into the existing API response.
5. The browser renders the result summary and candidate table, and passes the
   same response to the map. The map uses both family arrays, omits invalid
   coordinates, and groups candidates sharing exact coordinates.
6. CSV export serializes the retained response already in browser memory. It
   does not request another search or contact candidate IP addresses.

## Real-data searches

All three requests returned HTTP 200. Total matches equalled retained
candidates in every result; none was truncated. Every retained candidate had
a finite, in-range coordinate. Coordinate marker counts are lower than
candidate counts because multiple candidate records share exact coordinates.

| Location | Coordinates / radius | Search ID | Total / retained | IPv4 | IPv6 | Truncated | Valid candidate coordinates | Coordinate markers | Engine processing | API response duration | Browser map render | Provenance |
| --- | --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Karachi | 24.8607, 67.0011 / 5 km | `9160a0c0-7745-4ef3-bcfe-eb85d0caf0f6` | 2,883 / 2,883 | 2,139 | 744 | No | 2,883 | 61 | 273.580 s | 273,930.6 ms | Not captured | `PATH_UNAVAILABLE` |
| Lahore | 31.5204, 74.3587 / 5 km | `365721c6-3cd1-4139-a3af-2a226fba351d` | 714 / 714 | 587 | 127 | No | 714 | 50 | 255.047 s | 255,139 ms | 43.1 ms | `PATH_UNAVAILABLE` |
| Islamabad | 33.6844, 73.0479 / 5 km | `b422f52a-d595-4d98-a7e5-297806bf0a5f` | 2,792 / 2,792 | 2,506 | 286 | No | 2,792 | 49 | 269.498 s | 269,876.5 ms | 179.4 ms | `PATH_UNAVAILABLE` |

Browser map-render timing, measured from the API resource's `responseEnd` to
the map-ready status, was approximately **43.1 ms** for Lahore and
**179.4 ms** for Islamabad. Karachi's separate Playwright response waiter
timed out at 170 seconds while the full dataset scan continued; the browser
subsequently completed the search, and its final API duration was recovered
from Resource Timing. A distinct Karachi render duration was therefore not
captured. No additional full-dataset search was run to repeat that measurement.

The responses retain `CANDIDATE_GEOGRAPHIC_ASSOCIATION` and
`geographic_accuracy_verified: false`. The coordinates above are test inputs,
not ground truth. These results are approximate dataset associations and do
not locate devices, subscribers, or network endpoints.

## Browser acceptance and CSV/map consistency

The dashboard loaded after a fresh local browser reload, and its health
indicator reported the local API reachable. Real results showed the search
centre separately from the candidate associations. For each search, the
frontend map's candidate-record count matched the retained API arrays; the
omitted-coordinate count was zero. Both IPv4 and IPv6 totals and retained
arrays appeared in the result.

The real Karachi response was exported in the browser. The captured UTF-8
Blob had the expected BOM bytes (`EF BB BF`), **2,883 data rows** plus the
header, and **2,139 IPv4 / 744 IPv6** rows. All data-row `search_id` values
matched the API response. The export metadata included the search ID, and
`candidates_truncated` was false, consistent with the hidden truncation
warning for this response.

Additional browser-only responses were deliberately stubbed to exercise
failure states without another full CSV scan:

- A 503 after a synthetic successful response left its search ID and map
  counts unchanged.
- A synthetic truncated response displayed the retained-only warning and
  export message; its CSV had two candidate rows, `candidates_truncated=true`,
  and a UTF-8 BOM. Export did not add an API request.
- A synthetic empty response showed the search centre and empty state,
  disabled export, and hid the truncation warning.
- A dataset-like `<img ...>` string remained literal table text; no image
  element was created.

At a **375 px** viewport with real results present, after the CSS correction,
the document width was **360 px**, the map was **302 px** wide, and the
50-row candidate table remained in its horizontally scrollable region. There
was no page-level horizontal overflow.

## Performance and memory observations

- Full dataset scans took approximately **255–274 seconds** of engine
  processing for the requested 5 km locations.
- Browser-observed API response durations were approximately **255–274
  seconds**. Response transfers were approximately 1.1–4.4 MB.
- Map rendering after response completion took approximately **43–179 ms**
  for the two searches with a captured render timestamp.
- The result arrays retained 714–2,883 candidates; the map displayed
  49–61 coordinate markers after exact-coordinate grouping.
- During the Karachi scan, Windows reported the Uvicorn process working set
  at approximately **52.8 MiB** in one snapshot. This is not a peak or
  before/after comparison. No reliable peak-memory measurement was collected.

No performance improvement is claimed; no comparable baseline was measured.
No database, index, or cache was introduced.

## Security, privacy, and integrity checks

- The application listener was bound only to `127.0.0.1`.
- Browser request monitoring during the Lahore and Islamabad real searches
  recorded no off-origin requests. Fresh reload checks also observed only
  same-origin assets and health checks. No tile requests, remote scripts,
  fonts, geocoding, analytics, or external data APIs were used.
- Application API interactions are limited to the local health and
  geographic-discovery routes; the frontend and Leaflet assets are served
  locally. The discovery engine parses IP ranges and coordinates; it does not
  connect to candidate IPs. No RDAP, BGP/ASN/ISP service, SpiderFoot, Nmap, or
  other scanner was invoked. Existing BGP-related models/utilities are not
  live integrations.
- Candidate text is rendered with text nodes. The browser injection check
  created no image element; map popup safety is also covered by the focused
  map tests.
- CSV formula-leading text protection and CSV quoting are covered by the Node
  tests; the real response's CSV was inspected for row counts, family counts,
  metadata, and BOM.
- `git check-ignore` confirmed the DB-IP CSV remains excluded. Dataset and
  manifest hashes were unchanged after the searches.
- No files were staged, committed, or pushed.

## Documentation review and changes

The current [web README](../web/README.md) accurately describes local-only
map assets, the no-basemap default, retained-candidate export, and geographic
limitations. It does not claim verified physical locations, complete Internet
coverage, authenticated provenance from a path match, or live ASN/ISP/BGP
correlation. Earlier implementation reports describe their respective
milestone states and were left as historical records.

Files changed for this acceptance audit:

- `web/frontend/styles.css` — constrain the results column to one shrinkable
  grid track, fixing the reproduced populated-results overflow at narrow
  widths.
- `docs/web-dashboard-acceptance-report.md` — this report.

## Test results

| Check | Result |
| --- | --- |
| Web tests in `.venv-web` (`unittest discover -s tests/web`) | **13 passed** |
| Map and CSV Node tests | **14 passed** (7 CSV, 7 map) |
| `node --check` for `app.js`, `map-view.js`, `csv-export.js` | **Passed** |
| Normal Python regression suite | **73 passed** |
| Real browser searches | **3 completed**, all HTTP 200 |
| External browser requests observed in monitored real searches | **0** |
| Failed automated tests / skipped tests | **0 / 0** |

One Playwright response waiter timed out at 170 seconds during the Karachi
scan. The underlying real-data request continued and completed successfully;
the browser result and its response duration were verified afterward. This
measurement limitation is recorded above and was not treated as an endpoint
failure.

## Remaining limitations

- The manifest's recorded original path is unavailable locally, so runtime
  provenance is `PATH_UNAVAILABLE` despite the dataset checksum matching the
  manifest value.
- Coordinates are approximate database associations. They do not prove a
  physical device or subscriber location.
- Search results are limited by the engine's configured retention cap; a
  future truncated result would contain retained candidates only.
- The map has a coordinate grid but no basemap. Runtime map assets are local;
  results still require the local dataset and server.
- Full scans of this 692 MB CSV took over four minutes on this environment.

No essential acceptance check was skipped. No dataset, manifest, discovery
engine, result model, or global Python package was modified.

## Final status

`WEB_DASHBOARD_ACCEPTANCE_PASSED`
