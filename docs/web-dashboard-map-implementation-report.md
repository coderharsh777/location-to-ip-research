# Local Interactive Map Implementation Report

## Status

`WEB_DASHBOARD_MAP_IMPLEMENTATION_COMPLETE`

The dashboard map uses locally served Leaflet with no basemap or tile layer.
It reads the last successful discovery response already held by the browser;
no API or discovery-engine changes were needed.

## Files created and modified

- Updated [web/frontend/index.html](../web/frontend/index.html) with the map
  panel, legend, status and empty state, plus same-origin Leaflet assets.
- Updated [web/frontend/app.js](../web/frontend/app.js) to create one map view,
  update it only when a valid successful result is rendered, and clear it
  alongside the displayed result.
- Updated [web/frontend/styles.css](../web/frontend/styles.css) for responsive
  map sizing, the legend, the distinct centre marker, family-specific
  candidate styles, and popup presentation.
- Added [web/frontend/map-view.js](../web/frontend/map-view.js) for coordinate
  validation, candidate grouping, safe popups, Canvas rendering, batch
  scheduling, status counts, map bounds, and empty/clear behavior.
- Added the official Leaflet runtime assets under
  [web/frontend/vendor/leaflet/](../web/frontend/vendor/leaflet/):
  `leaflet.js`, `leaflet.css`, `LICENSE`, and the five CSS-referenced images.
- Updated [tests/web/test_dashboard_routes.py](../tests/web/test_dashboard_routes.py)
  to verify same-origin Leaflet asset serving.
- Added [tests/web/test_map_view.cjs](../tests/web/test_map_view.cjs) for map
  behavior and 10,000-candidate batching.
- Updated [web/README.md](../web/README.md) with map behavior and limitations.
- Created this report.

No backend route, API schema, discovery engine, milestone model, dataset, or
manifest was modified.

## Leaflet source and license

- Version: **1.9.4**.
- Source: official [Leaflet v1.9.4 GitHub release](https://github.com/Leaflet/Leaflet/releases/tag/v1.9.4).
- License: **BSD 2-Clause**. The matching license notice from the official
  `v1.9.4` tag is included as `web/frontend/vendor/leaflet/LICENSE`.
- The runtime JavaScript and CSS are served from the local application under
  `/static/vendor/leaflet/`; no CDN or remote script is referenced.
- Leaflet's `EPSG:4326` CRS is used to cover the full latitude range accepted
  by the API. A local graticule provides coordinate context without geographic
  outline data.

## Coordinates and behavior

The map uses the existing response fields without renaming them:

- Search centre: top-level `latitude` and `longitude`.
- IPv4 candidates: `candidates.ipv4[].latitude` and
  `candidates.ipv4[].longitude`.
- IPv6 candidates: `candidates.ipv6[].latitude` and
  `candidates.ipv6[].longitude`.
- Popup details, when present: `address_family`, `ip_start`, `ip_end`,
  `country`, `region`, `city`, candidate `latitude` and `longitude`,
  `distance_km`, and `result_label`.

Coordinates are accepted only when they are finite numbers, with latitude in
`[-90, 90]` and longitude in `[-180, 180]`. Missing and invalid candidate
coordinates are not relocated or replaced with the search centre; they are
omitted and counted. The user-provided centre is represented by a separate
prominent marker. IPv4 and IPv6 use distinct candidate styles and both remain
on the map regardless of the active table tab.

The map reuses its instance and replaces its layers when a new successful
response arrives. A later failed search does not call the map update, so the
prior successful map is preserved. Clearing the displayed result removes its
markers. Empty results show the search centre and an explanatory empty state.
The map does not send a discovery request when a user inspects, pans, or zooms.

Candidate associations are approximate dataset coordinates, not verified
physical locations of devices, subscribers, or endpoints. Only retained
records are plotted; the dashboard preserves the truncation warning.

## Rendering and popup safety

Candidate circle markers use Leaflet's Canvas renderer. Candidates at exactly
the same coordinates share one coordinate marker; the popup lists their
records in pages of 20, and mixed-family groups have a distinct style. This
preserves the candidate-record count without placing thousands of custom DOM
markers. Unique coordinate groups are added in `requestAnimationFrame`
batches of 250.

Popup elements are built as DOM nodes, with candidate values assigned using
`textContent`. Candidate IP values are displayed as text, not links. The
centre marker's small HTML fragment is static application markup; dataset
values are not interpolated into HTML. No local filesystem paths are shown.

## Browser and network verification

The dashboard was loaded in the integrated browser from the local server at
`127.0.0.1`. During a fresh reload, requests were recorded for the page,
local CSS/JavaScript (including Leaflet), and `/api/health`; all were
same-origin. External requests were intercepted and the observed external
request count was **zero**. No tile layer exists, and no tile, geocoding,
analytics, remote script, or remote font request was made.

With synthetic API responses, browser checks observed:

- Before a search, the map empty state and local Leaflet controls rendered.
- A response with one valid IPv4, one valid IPv6, and one invalid candidate
  plotted **2 candidate records at 2 coordinate markers**, showed the
  separate search centre, and reported **1 omitted** candidate.
- Switching the result family tab did not change map counts.
- A failed later search preserved the previous search ID and map counts.
- An empty successful search showed its centre and the no-candidates state;
  clearing the result reset the map to its initial state.
- At a 375-pixel viewport, the map rendered at 302 by 300 pixels without
  horizontal document overflow.
- Export remained available after a successful retained-candidate response;
  the dashboard displayed its CSV success message. Automated CSV tests also
  passed.

These are synthetic-response UI checks, not a production-dataset search. The
Leaflet attribution link is a user-clickable link; the link itself did not
cause an external request during load or map use.

## Performance observation

A browser run supplied **10,000 valid unique-coordinate candidates** (5,000
IPv4 and 5,000 IPv6). All **10,000** records were plotted with **0 omitted**.
The map reached its ready status in approximately **2.7 seconds** in the
integrated browser used for this run; the table continued to render its
existing 50-row page. The map used Canvas rendering and chunked marker
creation. This is one synthetic observation, not a performance guarantee
across devices or browsers. Dense overlapping results are grouped by exact
coordinate; the default map does not spatially cluster nearby, distinct
coordinates.

## Validation results

- Web tests in `.venv-web`: **13 passed**.
- Map and CSV Node tests: **14 passed**.
- `node --check` for `app.js`, `map-view.js`, and `csv-export.js`: **passed**.
- Existing regression suite using the normal Python environment:
  **73 passed**.
- Local static serving tests confirmed Leaflet JavaScript, CSS, license, and
  referenced images are served by the application.
- Browser network capture during local page reload: **same-origin requests
  only; zero external requests**.

Dataset and manifest SHA-256 values match the prior integrity verification:

```text
data/dbip-city-lite-2026-10.csv
28f4b1e7ddcf8d88768383d6b3140b4eac726b27448d1eb94a99a97637352711

dataset_manifest.json
7fd5c400cf12a3d8de62a66a0a52224234ce51c91f61a3c7a400a024a097eb98
```

No candidate IP addresses were contacted, scanned, or probed. No global
Python packages were modified. No Git files were staged, committed, or pushed.

## Limitations

- There is no geographic basemap; the graticule supplies coordinate context
  only. An approved local geographic asset could be considered separately.
- Offline behavior applies to map assets and interaction when the local server
  and required local dataset are available. API results still depend on that
  local dataset.
- Candidate coordinates remain approximate dataset associations. They do not
  identify physical devices, subscribers, or endpoints.
- A truncated response contains only retained candidates. Map counts represent
  retained records and coordinate markers, not all matches in the dataset.
- The measured 10,000-marker timing is environment-specific; no cross-device
  performance target or browser matrix was part of this implementation.
