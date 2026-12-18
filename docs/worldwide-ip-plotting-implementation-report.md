# Worldwide IP Geography Plotting Implementation Report

## Architecture implemented

WORLDWIDE mode remains separate from geographic SEARCH mode. It uses:

- zoom-dependent aggregate rows from the derived SQLite index;
- R*Tree viewport candidate lookup for detailed records;
- exact inclusive `latitude` and `longitude` predicates after R*Tree selection;
- separate IPv4 and IPv6 counts in aggregate/detail rendering;
- bounded result limits and stale-request protection in the browser;
- explicit approximate DB-IP association and evidence language;
- the existing local Leaflet setup without external tiles.

The derived index preserves source row numbers, IP start/end text, address
family, geographic labels, and coordinates. IP ranges are not expanded.

## Reliability remediation

The spatial index builder now:

- checks for empty coordinates before numeric conversion;
- reports missing and invalid coordinates separately;
- validates the live CSV SHA-256 against the manifest;
- hashes the source with 8 MiB streaming chunks;
- uses an OS-held build lock to reject concurrent builds;
- streams the source with `csv.reader`;
- builds aggregates incrementally in SQLite instead of a Python-wide dictionary;
- validates SQLite integrity and required tables;
- verifies geographic record and R*Tree counts match;
- writes to a temporary database;
- replaces the final database only after validation succeeds.

The original CSV is opened read-only. `.sqlite3.tmp` and `.build.lock` files
are ignored under `data/`.

## Files changed

- `.gitignore`
- `src/location_ip_research/services/spatial_index.py`
- `tests/test_spatial_index.py`
- `tests/web/test_dashboard_routes.py`
- `web/frontend/app.js`
- `web/frontend/map-view.js`
- `docs/spatial-index-audit-report.md`
- `docs/worldwide-ip-plotting-implementation-report.md`

Existing backend schemas/routes and map/search code were verified and remain
compatible.

## Tests executed

- Spatial index Python fixture tests: 6 passed.
- Dashboard route and geographic discovery API tests.
- JavaScript syntax checks.
- Leaflet map and CSV Node tests.
- Full Python regression suite: 79 passed.
- Node map/CSV suite: 15 passed.

No full 7.78-million-record index build or full production CSV scan was
performed.

## Browser verification

Fixture-backed browser smoke verification passed mode switching, Search
Escape behavior, and 1366×768 viewport geometry with no page overflow. The
synthetic fixture coordinates were outside the Pakistan default viewport, so
the visible aggregate count remained correctly zero. A real aggregate/range
browser pass requires an approved production index. This implementation does
not claim that the production dataset was loaded or plotted.

## Remaining blockers

- A full production index is absent.
- Peak process working-set memory and production disk growth are not yet
  empirically measured.
- The full DB-IP dataset must be revalidated by a controlled production build
  before browser-wide plotting is accepted.
- A production index build could require substantial time and disk resources.

## Full index build safety

A full index build is not safe to attempt without:

1. 12 GB or more free disk space.
2. A stable 8 GB Windows environment with no low-memory pressure.
3. Successful synthetic tests for checksum mismatch and build locking.
4. An operator-approved PowerShell command.

After those checks, use the controlled command in
`docs/spatial-index-audit-report.md`.

## Exact next steps

1. Review and approve the remediation report.
2. Run a synthetic or small-file builder test as already implemented.
3. Execute the controlled 12 GB free-space command.
4. Inspect the returned index counts and disk size.
5. Run API aggregate/record smoke tests against the production index.
6. Verify viewport plotting in browser mode at desktop and mobile sizes.
7. Do not alter or delete the source CSV.
