# Interactive Map Feasibility and Integration Design

## Status

`WEB_DASHBOARD_MAP_DESIGN_COMPLETE`

This is a read-only feasibility audit. No map, source-code, API, dependency,
dataset, or manifest changes were made. No packages or map assets were
downloaded, and no tile requests were sent. The only repository file created
for this task is this report.

## Project files inspected

- [Dashboard HTML](../web/frontend/index.html)
- [Dashboard JavaScript](../web/frontend/app.js)
- [Dashboard styles](../web/frontend/styles.css)
- [FastAPI application](../web/backend/app.py)
- [API schemas](../web/backend/schemas.py)
- [Backend discovery adapter](../web/backend/services.py)
- [Serialized discovery result model](../src/location_ip_research/models/discovery_result.py)
- [Frontend implementation report](./web-dashboard-frontend-report.md)
- [CSV export report](./web-dashboard-csv-export-report.md)

## Existing API coordinate contract

The actual serialized response fields are:

| Purpose | Response field |
| --- | --- |
| Search centre latitude | top-level `latitude` |
| Search centre longitude | top-level `longitude` |
| Search radius | top-level `search_radius_km` |
| IPv4 candidate coordinates | `candidates.ipv4[].latitude`, `candidates.ipv4[].longitude` |
| IPv6 candidate coordinates | `candidates.ipv6[].latitude`, `candidates.ipv6[].longitude` |
| Candidate family | `candidates.ipv4[]` / `candidates.ipv6[]`, with each candidate's `address_family` (`4` or `6`) |

Candidate coordinates are the DB-IP record coordinates, not coordinates of
an IP endpoint, device, user, or subscriber. Candidate records also contain
`ip_start`, `ip_end`, `country`, `region`, `city`, `distance_km`,
`matching_method`, `geographic_granularity`, `evidence_limitations`, and
`result_label`. The fixed classification is
`CANDIDATE_GEOGRAPHIC_ASSOCIATION`. The response states
`geographic_accuracy_verified: false`.

The discovery matcher parses coordinates as finite numbers within latitude
`[-90, 90]` and longitude `[-180, 180]`; missing or invalid coordinates are
skipped before a `CandidateAssociation` is constructed. The model stores
candidate latitude and longitude as floats. Therefore valid candidate
coordinates in an engine-generated response equal the retained count:
`len(candidates.ipv4) + len(candidates.ipv6)`, also exposed as
`returned_candidate_count`. A future frontend should still defensively
recheck finiteness and bounds before plotting.

A direct run against the existing synthetic fixture used search centre
`(0, 0)`, radius `20 km`, and the fixture's test candidate limit of `2`:

| Measure | Observed |
| --- | ---: |
| Retained candidates | 2 |
| Retained candidates with finite, in-range coordinates | 2 |
| IPv4 retained | 1 |
| IPv6 retained | 1 |
| Truncated | Yes |

This is a fixture-backed example, not a count for the production CSV. A
production count depends on the search response; the engine's default
candidate limit is 10,000. The response does not expose a `candidate_limit`
field, so the map should render only the returned arrays and honor
`candidates_truncated`, not infer omitted records.

## Library and local asset feasibility

The dashboard is plain HTML, CSS, and JavaScript. It already serves
`web/frontend/` at `/static` through FastAPI `StaticFiles`, with a dashboard
route resolved relative to the backend source file. The inspected frontend
contains no mapping library or geographic basemap assets. The local `data/`
directory contains application datasets and scripts, but no coastline,
boundary, raster tile, or vector tile basemap was found.

[Leaflet 1.9.4](https://leafletjs.com/reference-1.9.4.html) is identified by
its official installation page as the latest stable 1.x release; the
currently documented 2.0 line is beta. Leaflet 1.9.4 is released under the
[BSD 2-Clause License](https://github.com/Leaflet/Leaflet/blob/v1.9.4/LICENSE).
It has no per-use fee. If selected, vendor a pinned release's JavaScript,
CSS, required assets, and license notice in a local frontend subdirectory
(for example `web/frontend/vendor/leaflet/`). Keep all script and stylesheet
references same-origin; do not use the CDN snippets shown in Leaflet's
[installation guide](https://leafletjs.com/install.html). The existing
`/static` mount can serve those files without an API change, provided they
remain under the frontend directory. The map container must have an explicit
responsive height. Use vector circle markers rather than default image pins
where practical, or include Leaflet's required icon assets locally.

Leaflet's default CRS is EPSG:3857 and its Spherical Mercator projection clamps
latitude at approximately `±85.0511°`, while the API permits coordinates up
to `±90°`. A no-basemap design should use a geographic CRS such as
Leaflet's EPSG:4326 for full latitude coverage, or explicitly handle and
communicate any unsupported polar range. Test polar coordinates rather than
silently clamping them. An EPSG:4326 display is a coordinate visualization,
not a distance-accurate projection; the engine's `distance_km` remains the
distance authority.

## Basemap and tile options

| Option | Cost and licensing | Attribution and availability | Network / privacy |
| --- | --- | --- | --- |
| Leaflet with no basemap | Leaflet has no per-use cost; its BSD-2-Clause notice must be retained. No basemap-data license applies. | No provider attribution is needed. A graticule and coordinate labels can provide basic spatial context. | All library assets and map features can be served locally; no tile or external requests. **Recommended initial option.** |
| Local geographic asset | No tile-service fee. [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) states that its raster and vector map data are public domain; it encourages, but does not require, credit such as “Made with Natural Earth.” | A simplified, low-resolution country/coastline GeoJSON or vector layer can be packaged and served by the existing `/static` route. Check the chosen file's version, source notes, and accuracy caveats. No such basemap asset is currently present. | No runtime external request once a reviewed asset is included locally. Asset sourcing and repository size would need approval in a later implementation task. |
| External hosted raster/vector tiles | OSM data is ODbL-licensed and free to use with attribution; that does **not** make OSM's tile service an unrestricted free API. Commercial or community-hosted providers may offer free tiers, but quotas, API keys, attribution, and terms vary and can change. | OSM Standard tiles are best-effort, have no SLA, require visible attribution and caching, and can be blocked if policy is not followed. Other providers require an individual review of their terms and attribution. | Every visible map area causes external requests. The provider can observe request time, public client IP, and tile coordinates that reveal the viewed region. Requires separate explicit approval and is not recommended by default. |
| Self-hosted tiles | The data may be free, but building and serving tile archives has operational, storage, and maintenance costs. Data terms and attribution still apply. | Requires sourcing, generating/updating, and serving a compatible tile set. No tile server or tile archive is present in this project. | Can avoid third-party requests at runtime, but is unnecessary for the first map and is not a $0 operational solution in all deployments. |

The [OpenStreetMap copyright page](https://www.openstreetmap.org/copyright)
identifies OSM data as ODbL and requires visible attribution. The
[OSM Standard Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/)
states that the tile servers are donation-funded, capacity-limited,
best-effort with no SLA, and prohibits bulk downloading and offline
prefetching. It also requires HTTPS, visible attribution, and honoring cache
headers (or a seven-day minimum cache where those headers cannot be read).
The separate [vector tile policy](https://operations.osmfoundation.org/policies/vector/)
also describes best-effort service, attribution, caching, and restrictions on
bulk/offline downloads. These policies make an OSM-hosted tile layer
inappropriate as an implicit default for this local-only dashboard.

### Recommendation

Use locally served Leaflet 1.9.4 with **no basemap and no tile layer** for the
first implementation. Show the search centre, candidate markers, coordinate
grid/labels, legend, and an explicit no-basemap notice. This is the lowest-cost
option with no silent external requests. If geographic context is later
required, evaluate a small local Natural Earth outline as an explicit static
asset after approving its source and size; it is public domain and does not
call a remote tile service at runtime. Do not silently add an external tile
provider. Any provider requires a separate decision covering terms,
cost/quotas, attribution, availability, and privacy.

## Recommended map behavior and architecture

- Read the existing successful response already held by the dashboard; do not
  add a discovery request or new backend route.
- Plot one distinct search-centre symbol from top-level `latitude` and
  `longitude`. Label it as the user-provided search centre.
- Plot retained candidate coordinates from both family arrays. Use visually
  distinct symbols and a legend for IPv4 and IPv6; do not use marker color
  alone. Family tabs/controls may filter presentation, but never imply a
  separate search.
- Before plotting, require numeric finite latitude/longitude values within
  `[-90, 90]` and `[-180, 180]`. Omit invalid records and show an explicit
  omitted-coordinate count. The current engine contract makes such omissions
  unexpected, but the guard protects against malformed future responses.
- Marker inspection should include the actual address family and range, the
  source coordinate, available geographic labels, distance, and
  `result_label`. Build popup content from DOM nodes and assign untrusted
  dataset strings with `textContent`; do not pass them as popup HTML.
- Keep the candidate table as the accessible, keyboard-friendly alternative
  to map interaction. Synchronize selection where feasible and announce
  marker/result counts through a live region.
- On a successful result, fit the view to the search centre and valid
  candidates with sensible padding. Keep the search-centre marker visible for
  empty results and show “No retained candidate coordinates to plot” rather
  than an empty or misleading map. If all records fail the defensive
  coordinate guard, show the centre and a distinct warning.
- Preserve the existing truncation warning. Map only retained results and
  label them as a non-exhaustive subset when `candidates_truncated` is true.
- Keep the visible caveat that these are approximate dataset associations,
  not verified device locations. Do not infer a device, subscriber, or
  endpoint from a marker.

The default retained-result cap is 10,000, so a naive set of thousands of
individual DOM marker elements could make interaction and rendering sluggish.
Use Leaflet's Canvas renderer for circle markers, create heavy layers in
`requestAnimationFrame` chunks, and avoid constructing popup markup until a
marker is selected. Consider screen-space aggregation for overlapping points
at low zoom; it must reveal the underlying records and must not shift their
stored coordinates. Benchmark with 10,000 synthetic candidates, including
many colocated points, before deciding whether a clustering plugin is needed.
Any plugin would add another vendored asset and license-review requirement.

## Proposed frontend changes (not implemented)

1. Add a map panel within the existing `#results-section`, preferably near the
   candidate table. Include a labelled map container with a stable minimum
   height, an IPv4/IPv6 legend, a coordinate-validity count, an empty-state
   message, and the approximation/truncation caveat.
2. Vendor the pinned Leaflet CSS/JavaScript and its license notice under
   `web/frontend/vendor/`. Add same-origin references in `index.html` before
   the map controller script. Do not add a package manager or external CDN.
3. Keep map behavior separate from API/business logic, for example in a
   `web/frontend/map-view.js` module with initialization, response update,
   result clear, coordinate filtering, and selected-candidate display
   functions. Feed it the same response object `app.js` already renders.
4. Add local map styling to `styles.css`, including responsive height,
   visible keyboard focus, a readable legend, accessible empty/error statuses,
   and styling that distinguishes the search centre from candidate
   associations.
5. Leave `web/backend/app.py`, schemas, services, and the discovery engine
   unchanged. The existing static mount already serves local frontend assets.

## Security and privacy implications

With the recommended local-only design, the map library and any approved
basemap data load from the same-origin `/static` endpoint. Do not add
geolocation permission prompts, CORS allowances, external scripts, URL
inputs, analytics, tile requests, or candidate-IP connections. Continue
binding the development server to `127.0.0.1`.

An external tile layer would disclose the user's public IP and the approximate
area being viewed to the tile provider. Dataset labels are untrusted input:
Leaflet popups must use safe DOM construction/text nodes, not raw HTML
interpolation. The map must present the `CANDIDATE_GEOGRAPHIC_ASSOCIATION`
classification and accuracy limitation prominently so markers cannot be
mistaken for physical locations.

## Unresolved decisions

- Whether the first implementation should remain basemap-free or include a
  reviewed local Natural Earth outline; the report recommends no basemap
  initially.
- Whether a future local coastline asset's storage/size and source record are
  acceptable for this repository.
- Confirm EPSG:4326 map behavior at the poles and choose an accessible,
  non-misleading marker aggregation strategy for dense/colocated 10,000-record
  results.
- Define browser performance targets and supported-device testing before
  selecting any clustering plugin.
- If an external provider is ever requested, separately approve the provider,
  its current free-tier/paid terms, attribution, key handling, availability,
  and privacy disclosure before adding any URL or request.

## Sources

Official references consulted on 2026-12-15:

- [Leaflet installation and stable/beta release guidance](https://leafletjs.com/install.html)
- [Leaflet 1.9.4 API reference](https://leafletjs.com/reference-1.9.4.html)
- [Leaflet 1.9.4 BSD 2-Clause license](https://github.com/Leaflet/Leaflet/blob/v1.9.4/LICENSE)
- [Leaflet quick start, including local self-hosting and popup HTML warning](https://leafletjs.com/examples/quick-start/)
- [Leaflet 1.9.4 Spherical Mercator latitude limit](https://github.com/Leaflet/Leaflet/blob/v1.9.4/src/geo/projection/Projection.SphericalMercator.js)
- [Leaflet 1.9.4 EPSG:4326 CRS source](https://github.com/Leaflet/Leaflet/blob/v1.9.4/src/geo/crs/CRS.EPSG4326.js)
- [OpenStreetMap copyright and ODbL attribution](https://www.openstreetmap.org/copyright)
- [OpenStreetMap Standard Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/)
- [OpenStreetMap Vector Tile Usage Policy](https://operations.osmfoundation.org/policies/vector/)
- [Natural Earth Terms of Use](https://www.naturalearthdata.com/about/terms-of-use/)

## Verification and scope

- Read the requested frontend, backend, result-model, and prior frontend/export
  reports.
- Verified the actual coordinate behavior from the matcher and ran a
  read-only search against the synthetic CSV fixture: **2 of 2 retained
  candidates had valid coordinates** (one IPv4 and one IPv6).
- Inspected current frontend/data paths; no Leaflet assets or basemap assets
  are present.
- No source files, tests, requirements, global packages, dataset, or manifest
  were modified. No downloads, tile requests, staging, commits, or pushes were
  performed.
