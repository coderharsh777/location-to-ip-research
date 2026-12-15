# Web Dashboard Frontend Report

**Status:** `WEB_DASHBOARD_FRONTEND_COMPLETE`

## Files created and modified

Created:

- `web/frontend/index.html`
- `web/frontend/app.js`
- `web/frontend/styles.css`
- `tests/web/test_dashboard_routes.py`
- `docs/web-dashboard-frontend-report.md`

Modified:

- `web/backend/app.py` to serve `/` and mount the local frontend assets at
  `/static`.
- `web/README.md` with dashboard usage, URL, startup, test instructions, and
  limitations.

No discovery-engine, model, manifest, dataset, global Python, or existing
test-file changes were made. No frontend framework or package was added.

## Dashboard and startup

Dashboard URL: `http://127.0.0.1:8000/`

PowerShell startup from the project root:

```powershell
Set-Location 'D:\Projects\location-to-ip-research'
& '.\.venv-web\Scripts\Activate.ps1'
python -m uvicorn web.backend.app:app --host 127.0.0.1 --port 8000
```

Static assets are resolved relative to `web/backend/app.py`, not the current
working directory. The dashboard uses same-origin `/api/health` and
`/api/geographic-discovery` requests and has no CDN, remote stylesheets, fonts,
or scripts.

## API integration and displayed response

The search submits this JSON shape:

```json
{
  "latitude": 24.8607,
  "longitude": 67.0011,
  "radius_km": 5
}
```

The backend's actual response was inspected through the application route
using the synthetic CSV fixture. The UI consumes the serialized
`DiscoveryResult.as_dict()` fields: search coordinates/radius, dataset and
provenance, processing duration, record and candidate totals, skip counters,
`candidates_truncated`, separately counted IPv4/IPv6 candidates,
`candidates.ipv4`, `candidates.ipv6`, and
`geographic_accuracy_verified`. Candidate rows use the actual serialized
`ip_start`, `ip_end`, `country`, `region`, `city`, `latitude`, `longitude`,
`distance_km`, and `result_label` fields.

Per-family returned counts are the lengths of those returned arrays; total
candidate counts are read from the engine's explicit total fields. No
substitute total is calculated. `source_path` is not shown in the browser.
Missing metadata is shown as unavailable, and a path match is explicitly not
presented as proof of authenticity. The backend does not serialize a
`candidate_limit` field; the dashboard preserves the engine's configured
limit and communicates returned counts and truncation instead.

The IPv4 and IPv6 tabs filter one completed search for display; they do not
trigger separate backend searches. Candidate lists paginate at 50 records per
page. A failed subsequent request does not replace the previous successful
result. Users can clear the currently displayed result.

## Verification

The `.venv-web` test suite, including actual FastAPI root/static routes and
synthetic-fixture API coverage:

```text
Ran 13 tests
OK
```

The normal project Python regression suite:

```text
Ran 73 tests
OK
```

`node --check web\frontend\app.js` passed. Pylance reported no errors in the
modified FastAPI application.

A temporary server bound to `127.0.0.1` was used for browser validation and
then stopped. The browser loaded `/`, `/static/styles.css`, and
`/static/app.js`; `/api/health` reported reachable. Browser checks used
intercepted synthetic API results for IPv4/IPv6 rendering, empty results,
truncation, provenance warnings, validation, HTTP/network failures, and
preservation of the last successful result. A dataset string containing an
HTML image payload rendered as text, with no injected image or script element.
The actual POST route was separately tested in-process with the synthetic
fixture; the production-sized CSV was not searched. A browser screenshot of
the rendered dashboard was captured during validation; no screenshot file was
added to the repository.

## Security and integrity

- The documented Uvicorn command binds only to `127.0.0.1`; no persistent
  server was left running.
- Dynamic dataset values are assigned as text, not HTML. No local filesystem
  path is rendered.
- The frontend makes no requests to candidate IPs and adds no scanning,
  external enrichment, or arbitrary URL input.
- No remote assets or external APIs are used.
- `.gitignore` continues to exclude `.venv-web/` and the DB-IP CSV. The
  dataset and manifest hashes were unchanged during this task.
- No files were staged, committed, or pushed.

## Known limitations

Results remain approximate candidate geographic associations, not verified
device or subscriber locations. Dataset provenance and coordinate accuracy
are not independently authenticated. A truncated result is not exhaustive.
The browser validation used a small synthetic dataset; a full production
search streams the large local DB-IP CSV and may take substantially longer.
Map visualization, CSV export, and live RDAP/BGP/SpiderFoot enrichment are
not implemented.

## Final status

`WEB_DASHBOARD_FRONTEND_COMPLETE`
