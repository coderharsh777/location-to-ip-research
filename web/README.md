# Local geographic discovery dashboard

The browser dashboard and FastAPI backend provide a local interface over the
existing `DiscoveryEngine`. The engine streams the configured DB-IP CSV and
returns its serialized candidate result; the frontend does not implement a
second matching or IP-range parser.

## Dashboard

Open `http://127.0.0.1:8000/` after starting the local server. Enter latitude,
longitude, and a radius in kilometres, then choose **Start discovery**. The
dashboard reports input errors, loading state, and API errors; a failed later
search leaves the last successful result visible. Use the IPv4 and IPv6 tabs
to filter the returned records for display only.

Results include the engine's totals and returned candidates, processing
statistics, provenance statuses, and truncation state. Candidate values are
rendered as text, not interpreted as HTML.

### Interactive map

The map uses locally served Leaflet **1.9.4** assets from
`web/frontend/vendor/leaflet/`, under Leaflet's BSD 2-Clause license (see the
bundled `LICENSE`). It is served by the existing `/static` mount; no CDN,
remote font, basemap, or tile provider is used. The default map shows a
latitude/longitude grid without geographic outlines, so it remains usable
without external internet access when the local server and dataset are
available.

The legend distinguishes the user-supplied search centre from IPv4 and IPv6
candidate associations. Candidate markers use only the latitude and longitude
returned for those candidates. Missing or out-of-range candidate coordinates
are omitted and counted; co-located records share a marker, with their
available details shown in a safe, paginated popup. The map uses the same
successful result as the table and CSV export, includes both families, and
does not make another discovery request when panning, zooming, or inspecting a
marker.

Candidate coordinates are approximate dataset associations, not verified
locations of devices, subscribers, or network endpoints. The map plots only
retained candidates; when the response is truncated, it remains a non-
exhaustive subset. Leaflet's attribution link is informational and is not
requested during normal map use. Browser verification confirmed that loading
and exercising the local map made no external requests; the map itself does
not require external network access.

### Export CSV

After a successful search with retained candidates, choose **Export CSV** in
the results summary. The browser downloads UTF-8 CSV rows from the currently
displayed successful response; it does not run another search. The export
includes all retained IPv4 and IPv6 candidates, regardless of the active family
tab or table page. The button remains disabled before a successful search and
when no candidates were retained.

When results are truncated, the dashboard warns that the file contains only
retained candidates and is not exhaustive. Dataset-derived text is CSV-quoted
and spreadsheet formula-leading values are neutralized. The stable columns
include search and dataset metadata plus the actual candidate address, location,
distance, matching, granularity, evidence-limitations, and classification
fields. The export retains the engine's candidate classification and
`geographic_accuracy_verified` value; it does not claim that ranges identify
devices or subscribers.

## Endpoints

- `GET /api/health` returns `{"status":"ok"}` when the API process responds.
  It does not check or claim that the dataset is ready.
- `POST /api/geographic-discovery` accepts geographic coordinates and a
  positive radius in kilometers. The engine's maximum radius is 500 km and
  its default candidate limit remains in effect.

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
an unavailable dataset returns HTTP 503, and unexpected processing failures
return a safe HTTP 500 response.

## Run locally

From the project root in PowerShell, activate `.venv-web` and start the server:

```powershell
Set-Location 'D:\Projects\location-to-ip-research'
& '.\.venv-web\Scripts\Activate.ps1'
python -m uvicorn web.backend.app:app --host 127.0.0.1 --port 8000
```

The API is bound to the loopback interface only. Do not change the host to
`0.0.0.0` or expose this development service publicly.

## Run web tests

In another PowerShell terminal:

```powershell
Set-Location 'D:\Projects\location-to-ip-research'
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
metadata does not become verified provenance, and a missing dataset produces
HTTP 503 rather than an empty success.

Returned ranges are **candidate geographic associations** based on approximate
database coordinates. They are not verified locations of devices, users, or
subscribers. When `candidates_truncated` is true, the returned arrays are
limited and must not be treated as exhaustive.

This backend performs no IP scanning or probing and does not add RDAP, BGP,
SpiderFoot, Nmap, external enrichment, or network lookups.

The local dashboard does not authenticate dataset provenance, verify the
accuracy of the dataset coordinates, or prove that a subscriber or device is
physically present at a returned location. Truncated results are not
exhaustive. The dashboard makes no candidate-address connections and has no
live external enrichment.
