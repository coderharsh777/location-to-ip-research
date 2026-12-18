# GEO/INTEL Full-Screen Map Correction

## Root cause

The map was nested inside the legacy scrolling `.page-shell` and bordered
`.map-panel`, with a fixed-width sidebar and sticky header consuming viewport
space. The frontend stylesheet also contained two accumulated dashboard
layouts, leaving competing sizing, positioning, and breakpoint rules. The
map's fixed-height `.map-stage` was therefore not the viewport-sized parent
the map view assumed; the search form remained in document flow and competed
with the map card. Recoloring the existing shell could not fix that geometry.

## Corrected layout

- Replaced the sidebar/card document with a full-viewport Leaflet container
  (`position: fixed; inset: 0; width: 100%; height: 100%`).
- Removed the sidebar, page shell, intro, metric cards, map card, long results
  table, methodology section, and mobile bottom navigation from the primary
  view; there is no leftover layout space.
- Added one floating GEO/INTEL topbar with family totals, search state,
  dataset/provenance status, CSV export, and the Search toggle.
- Moved the existing latitude, longitude, and radius form into a compact
  fixed-position drawer. It opens from Search and closes by button or Escape.
- Positioned Leaflet zoom controls bottom-left, reset view bottom-right, and
  status messages near the bottom edge.
- Kept the candidate detail panel on the right on desktop and a bottom sheet
  on mobile. Map controls are moved above the sheet while it is open.
- Added resize/orientation listeners and a `ResizeObserver`; Leaflet
  `invalidateSize()` also runs after the drawer/detail view changes.

## Preserved behavior

- Existing `GET /api/health` and `POST /api/geographic-discovery` are unchanged.
- IPv4/IPv6 result arrays, family/country marker filters, selection details,
  dataset provenance, and full retained-result CSV export remain available.
- CSV continues to use the existing serializer and preserves its BOM,
  metadata, and formula-injection protection.
- Marker data is rendered safely; invalid coordinates are omitted. No candidate
  IP connections, scanning, or new API endpoint were added.
- No tile provider is configured. The dark local graticule remains the
  background, and the UI explicitly reports that satellite imagery is
  unavailable. A tile layer is only added if both the centralized provider
  URL and attribution are explicitly configured and enabled.

## Browser checks

Browser verification used the existing FastAPI app with its discovery-engine
dependency overridden to the repository's synthetic geographic fixture. The
normal `/api/geographic-discovery` route and response schema were exercised;
no production dataset or external tile provider was contacted.

- Viewports: 1440×900, 1366×768, 390×844, and 375×812. The map measured exactly
  the viewport at each size; document scroll dimensions matched the viewport,
  no sidebar remained, and topbar controls stayed inside the viewport.
- At 390×844, search drawer bounds were 370×453 at x=10 and y=75; interactive
  form/filter buttons were at least 44 px high.
- At 390×844, the detail sheet was 390×523. The zoom and reset controls were
  positioned above the sheet; no horizontal or vertical page overflow occurred.
- Search open/close via Escape worked. Submitting latitude 0, longitude 0,
  radius 20 returned 3 candidates (2 IPv4, 1 IPv6) through the existing API.
- IPv6 and country filters changed the visible map result set.
- Clicking a candidate marker opened its detail panel; Escape closed it.
- The dataset status opened provenance details.
- Dragging changed the map pane position. Zoom controls changed candidate
  marker projection; wheel zoom produced Leaflet's zoom scale transition.
  Reset view was exercised and is additionally covered by the map unit test.
- CSV export was activated in the browser and the application reported its
  successful download state; the integrated browser did not expose a download
  event to the test harness. Serializer compatibility is verified by Node
  tests.
- No tile images were loaded. Screenshots were captured for the desktop full
  map and the mobile bottom-sheet view.

## Test results

- Web Python suite: 13 tests passed.
- Full Python suite: 73 tests passed.
- Node map and CSV suite: 15 tests passed.
- JavaScript syntax checks: `app.js`, `map-view.js`, and `csv-export.js` passed.

## Run locally

```powershell
Set-Location 'D:\Projects\location-to-ip-research'
& '.\.venv-web\Scripts\Activate.ps1'
python -m uvicorn web.backend.app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/`. The service remains bound to loopback.
