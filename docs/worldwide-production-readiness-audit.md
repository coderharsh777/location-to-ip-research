# Worldwide IP Geographic Plotting — Production Readiness Audit

Audit date: 2026-12-17
Repository: `D:\Project\location-to-ip-research`
Production build: **not run**
Production index present at audit time: **no**

## 1. Executive summary

**Overall status: READY WITH WARNINGS for a controlled index build; not ready
to claim production worldwide plotting.**

The builder streams the CSV, checks its manifest SHA-256, preserves IP ranges
without expanding addresses, builds into a same-directory temporary SQLite
database, and replaces the production index only after integrity and schema
checks. The audit tightened R*Tree consistency verification and lock error
handling. The worldwide API and frontend now support country and address-family
filters, bound individual records to 500, ignore stale viewport responses, and
render dataset text without interpreting it as HTML.

The production index was absent and was not built. Therefore, real-data API
performance, output size, memory use, and worldwide plots remain unverified.
The map uses locally served Leaflet but currently has **no geographic basemap
or land outlines**—only the dark graticule and result markers. Aggregate
responses are capped at 500 cells without an explicit truncation indicator,
so aggregate totals can under-represent a viewport at the cap. Address these
presentation and completeness limitations before relying on the dashboard for
production analysis.

DB-IP coordinates are approximate geographic associations. They do not prove
the physical location of an IP address, device, subscriber, or individual.

## 2. Files inspected

- `src/location_ip_research/services/spatial_index.py`
- `src/location_ip_research/dataset_validator.py`
- `dataset_manifest.json`
- `tests/test_spatial_index.py`
- `docs/spatial-index-audit-report.md`
- `docs/worldwide-explorer-implementation-report.md`
- `docs/DATASET_VALIDATION.md`
- `web/backend/app.py`
- `web/backend/schemas.py`
- `web/backend/services.py`
- `web/frontend/app.js`
- `web/frontend/map-view.js`
- `web/frontend/index.html`
- `web/frontend/styles.css`
- `web/README.md`
- `tests/web/test_dashboard_routes.py`
- `tests/web/test_geographic_discovery_api.py`
- `tests/web/test_map_view.cjs`
- `tests/web/test_csv_export.cjs`

The worktree already had uncommitted changes in these areas before this audit.
Those changes were preserved and integrated; this report describes the
audited code as it stands.

## 3. Current architecture

- A local FastAPI service uses the existing streaming discovery engine for
  coordinate/radius searches.
- Worldwide queries use a separate derived SQLite database at
  `D:\Project\location-to-ip-research\data\dbip-worldwide.sqlite3`.
- The index contains source records, a SQLite R*Tree, metadata, and
  precomputed grid counts. Grid aggregates are now keyed by country so that
  unfiltered cells can be combined while country-filtered cells remain
  queryable.
- At map zoom 1–8, the browser requests aggregated cells. At zoom 9–12, it
  requests individual records. API responses are limited to at most 500
  aggregates or records. No endpoint sends the complete dataset to the
  browser.
- IPv4 and IPv6 remain separate in the stored records, counts, API filters,
  and map styles. Country options come from the built index and are sent to
  both worldwide query endpoints.
- Leaflet and its assets are served locally. No external tile request is
  configured. There are no local geographic tile/outline assets in the
  inspected implementation.

## 4. Production index builder audit

| Requirement | Finding |
|---|---|
| Stream CSV row by row | Confirmed. `csv.reader` is iterated directly; the builder does not retain the CSV rows. |
| Never modify source CSV | Confirmed by code: source is opened for reading/hash only. The builder writes the derived `.sqlite3.tmp` file. |
| Preserve IPv4/IPv6 ranges | Confirmed. Endpoints are parsed for validation/family and stored as source text after trimming; ranges are not expanded. |
| Count missing and invalid coordinates separately | Confirmed. Blank coordinate fields increment `missing_coordinates`; nonnumeric, nonfinite, or out-of-range values increment `invalid_coordinates`. Both omit the record. |
| Duplicate and overlap policy | Exact `(ip_start, ip_end, latitude, longitude)` duplicates are counted and skipped by the SQLite unique constraint. Country/region/city differences do not make that tuple unique. Distinct overlapping ranges are retained; the builder does not merge or reject overlap. The separate validator checks overlap/order, and the manifest records a prior full scan with zero reported overlaps, but that scan was not repeated for this audit. |
| Exact R*Tree geographic filtering | Confirmed for record queries. R*Tree candidates are followed by exact inclusive latitude/longitude comparisons and optional family/country filters. |
| SHA-256 against manifest | Confirmed in code. The builder hashes the source in 8 MiB chunks and refuses to build on a missing or mismatched manifest SHA-256. This audit did not rehash the 692,751,220-byte CSV; the manifest declares the expected digest `28f4b1e7ddcf8d88768383d6b3140b4eac726b27448d1eb94a99a97637352711`. |
| Concurrent build lock | Confirmed. The builder uses an OS file lock (`msvcrt` on Windows, `flock` elsewhere). Lock acquisition errors alone are translated to the “another build” error; errors raised during the build body now propagate normally. |
| Validate temp before replacement | Confirmed. SQLite `integrity_check`, required tables, schema version 2, record/R*Tree counts, reciprocal row-ID matching, and R*Tree coordinate enclosure are checked before replacement. |
| Atomic replacement and failure safety | Confirmed. The temporary file is in the index directory and replaces the final file only after validation. A failure before replacement leaves an existing final index untouched. An interrupted/stale temporary file is deleted when the next build starts; builds restart from row 1 and do not resume. |

Country-specific aggregate storage required **schema version 2**. A version 1
index is now reported unavailable and must be rebuilt before worldwide
queries can use the country filter.

### Remaining builder caveats

- The SHA-256 pass occurs before the CSV streaming pass. The builder does not
  re-hash the file after indexing, so an external modification between those
  passes is not detected. The builder itself does not write to the source.
- Overlap detection is not part of index construction. Distinct overlapping
  ranges are preserved as separate source records by policy.
- On a failed build, the temporary database may remain until the next build
  removes it. The final index remains the prior valid file if replacement was
  not reached.
- The memory metric uses Python `tracemalloc`; it is not total process working
  set and excludes SQLite/native allocations and filesystem cache.
- `tracemalloc.stop()` is reached on successful builds, not through a `finally`
  on every failure path. The documented CLI exits after a failed build, but
  callers reusing `SpatialIndex.build()` in a long-lived Python process should
  ensure tracing is stopped after exceptions.

## 5. Worldwide plotting architecture audit

### Confirmed safeguards and capabilities

- The API offers bounded aggregate and record endpoints plus a country-list
  endpoint sourced from the built index.
- The aggregate endpoint groups across country dimensions when no country is
  selected. Country selection filters both aggregates and detailed records.
- Family selection filters the server query; aggregate family counts are
  masked to the selected family.
- Individual record queries use the R*Tree plus exact coordinate predicates
  and are limited to 500 rows. The API reports total/truncated information.
- Aggregate mode is a server-side grid, not a browser-side download of all
  records. Detailed mode also stays bounded; millions of individual markers
  are never sent to or rendered by the browser.
- Dataset-derived popup and detail values are placed in text nodes. The
  worldwide record popup was changed from HTML-string interpolation to
  DOM text content.
- Search and worldwide UI provide ready/loading/completed/error states.
  Empty results are shown as zero-result status; the search map also has an
  explicit empty-state panel.
- Viewport requests are debounced and protected by a serial token. Stale
  viewport responses are checked both before and after JSON parsing, and
  switching modes invalidates outstanding viewport responses. Requests are
  not actively aborted, so stale work may still complete server-side.
- Map zoom is constrained to the supported minimum zoom of 1 and maximum 12.
- The API's existing default result limit remains 500. No external map tiles
  or dependencies were added.

### Remaining architecture defects and limitations

1. **No geographic basemap:** only the graticule and plotted markers render.
   The map can be navigated worldwide, but there are no land outlines or
   locally hosted geographic tiles. This limits geographic interpretation
   and does not meet a requirement for a contextual worldwide basemap. Do not
   add external tile requests; provide/approve a locally hosted basemap or
   outline asset before production release.
2. **Aggregate cap is not surfaced:** up to 500 cells are returned, but the
   response has no aggregate truncation flag. The frontend sums counts from
   returned cells for its top metrics. If more than 500 cells match, some
   cells and their counts are omitted without a clear completeness warning.
   Keep the 500 limit; add an explicit truncation/total-cell signal before
   treating low-zoom metrics as complete.
3. **Detailed records are bounded to the first 500:** the API supports
   `offset`, but the frontend currently requests offset 0 only. A truncated
   viewport advises refining/zooming instead of offering paging. This is a
   deliberate safeguard against huge marker sets, but a complete detail
   workflow needs bounded pagination or further zooming.
4. **No production data verification:** the production index was absent at
   audit time. Fixture tests validate code paths but cannot establish
   production index correctness, query latency, or rendered worldwide
   distributions.
5. **Attribution/provenance:** the student reports that the professor/teacher
   supplied the local CSV, and the dashboard attribution is implemented.
   DB-IP is identified as the publisher from dataset information; the teacher's
   original download history, release identity, and local license coverage
   remain unverified.

## 6. Memory and disk risk assessment

### Measured in this environment

- Dataset file exists and is **692,751,220 bytes** (about 660.7 MiB).
- Manifest exists and declares the expected SHA-256 shown above.
- The production SQLite index was not present.
- The D: volume reported **801,419,563,008 bytes free** (about 746.6 GiB) at
  audit time. This is a point-in-time measurement, not a reserved build
  allocation.
- No production build duration, database size, or production peak memory was
  measured.

The manifest contains a prior full validation record of 7,786,864 input rows
from 2026-12-04. This is historical manifest data, not a fresh scan or build
result from this audit.

### Estimates and operational risks

- CSV iteration is streaming; records and aggregates are written to SQLite.
  For each accepted source row, the builder performs one record insert, one
  R*Tree insert, and six aggregate upserts. This operation count describes
  the code, not measured throughput.
- SQLite is configured with `temp_store=FILE`; journals are disabled for the
  temporary build database. The temporary database and an existing final
  database coexist until replacement. Any operator-created rollback backup
  also consumes space.
- Final database size and peak working set cannot be estimated reliably from
  the synthetic fixtures. The 746.6 GiB currently free is ample in absolute
  terms, but continue monitoring free space and do not treat it as a tested
  requirement.
- The reported duration starts after the checksum pass and includes lock wait,
  database writes, validation, and replacement. It does not measure checksum
  time separately. A failed build does not produce the normal final metrics.
- The build is restartable, not resumable. A subsequent run removes the stale
  `.tmp` file and starts over. If a build fails, check the final index and
  available space before retrying.

## 7. Test results

Executed after the audit changes, using the existing `.venv-web` and Node:

- Core Python: **82 tests passed**.
- Web/API Python: **15 tests passed**.
- JavaScript map and CSV suites: **16 tests passed**.
- JavaScript syntax checks: passed.
- The Python fixture tests exercised checksum rejection, lock behavior,
  missing/invalid coordinates, duplicate handling, IPv4/IPv6, country
  filtering, aggregate grouping, bounded records, and R*Tree consistency.
- No production CSV scan, production index build, external network lookup, or
  tile request was performed.

The system `python` lacked pytest and FastAPI; validation used the existing
project environment instead. No package was installed.

## 8. Production build prerequisites

Before starting:

1. Confirm the dataset and manifest are the intended, access-controlled
   project files:
   - `D:\Project\location-to-ip-research\data\dbip-city-lite-2026-10.csv`
   - `D:\Project\location-to-ip-research\dataset_manifest.json`
2. Confirm dataset provenance and DB-IP license/attribution obligations.
3. If an index already exists, make a rollback copy on the same volume and
   ensure sufficient free space for the temporary build plus the existing
   index and backup. No empirically justified minimum size is available.
4. Use the existing `.venv-web\Scripts\python.exe`; do not install packages
   for this build.
5. Ensure the API is not relying on the index during replacement and that no
   other build is running. The lock prevents concurrent builds.
6. Expect the builder to verify the source SHA-256 against the manifest and
   exit nonzero before replacement if it does not match.

## 9. Exact PowerShell production build command

**This is documented for operator execution only; it was not run during this
audit.** Run it from a PowerShell session after completing the prerequisites:

```powershell
Set-Location 'D:\Project\location-to-ip-research'

$source = 'D:\Project\location-to-ip-research\data\dbip-city-lite-2026-10.csv'
$manifest = 'D:\Project\location-to-ip-research\dataset_manifest.json'
$index = 'D:\Project\location-to-ip-research\data\dbip-worldwide.sqlite3'
$python = 'D:\Project\location-to-ip-research\.venv-web\Scripts\python.exe'
$src = 'D:\Project\location-to-ip-research\src'

foreach ($path in @($source, $manifest, $python)) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        throw "Required build input not found: $path"
    }
}

$disk = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'"
Write-Host ("Free space on D: before build: {0:N2} GiB" -f ($disk.FreeSpace / 1GB))

$previousPythonPath = $env:PYTHONPATH
try {
    $env:PYTHONPATH = $src
    & $python -B -m location_ip_research.services.spatial_index `
        --dataset $source `
        --manifest $manifest `
        --index $index
    if ($LASTEXITCODE -ne 0) {
        throw "Spatial index build failed with exit code $LASTEXITCODE"
    }
}
finally {
    if ($null -eq $previousPythonPath) {
        Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue
    }
    else {
        $env:PYTHONPATH = $previousPythonPath
    }
}
```

Expected successful output is a JSON report containing `indexed_records`,
separate IPv4/IPv6 counts, invalid/missing coordinate counts, duplicate and
omitted counts, `build_duration_seconds`, `disk_size_bytes`, and
`peak_memory_bytes`. The last field is Python traced memory, not total process
memory. The manifest's prior row counts are not a substitute for this output.

## 10. Post-build verification

1. Confirm the command exited with code 0 and the index exists at
   `D:\Project\location-to-ip-research\data\dbip-worldwide.sqlite3`.
2. Verify SQLite integrity, schema version 2, source SHA metadata, record/R*Tree
   counts, and that every record has a matching R*Tree row. Example:

   ```powershell
   $verify = @'
   import sqlite3
   from pathlib import Path

   index = Path(r"D:\Project\location-to-ip-research\data\dbip-worldwide.sqlite3")
   expected_sha256 = "28f4b1e7ddcf8d88768383d6b3140b4eac726b27448d1eb94a99a97637352711"
   if not index.is_file():
       raise SystemExit(f"Index not found: {index}")
   connection = sqlite3.connect(index.as_uri() + "?mode=ro", uri=True)
   try:
       integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
       print("integrity_check:", integrity)
       metadata = dict(connection.execute(
           "SELECT key, value FROM metadata WHERE key IN ('schema_version', 'source_sha256')"
       ))
       print("metadata:", metadata)
       records = connection.execute("SELECT COUNT(*) FROM geographic_records").fetchone()[0]
       rtree = connection.execute("SELECT COUNT(*) FROM geographic_rtree").fetchone()[0]
       missing = connection.execute(
           "SELECT COUNT(*) FROM geographic_records r "
           "LEFT JOIN geographic_rtree t ON t.id = r.id WHERE t.id IS NULL"
       ).fetchone()[0]
       orphaned = connection.execute(
           "SELECT COUNT(*) FROM geographic_rtree t "
           "LEFT JOIN geographic_records r ON r.id = t.id WHERE r.id IS NULL"
       ).fetchone()[0]
       mismatched_coordinates = connection.execute(
           "SELECT COUNT(*) FROM geographic_records r "
           "JOIN geographic_rtree t ON t.id = r.id "
           "WHERE t.min_lat > r.latitude OR t.max_lat < r.latitude "
           "OR t.min_lon > r.longitude OR t.max_lon < r.longitude"
       ).fetchone()[0]
       print(
           "record_count:", records,
           "rtree_count:", rtree,
           "unmatched_records:", missing,
           "orphaned_rtree_rows:", orphaned,
           "coordinate_mismatches:", mismatched_coordinates,
       )
       if integrity != "ok":
           raise SystemExit("SQLite integrity check failed")
       if metadata.get("schema_version") != "2" or metadata.get("source_sha256") != expected_sha256:
           raise SystemExit("Index metadata did not match the expected build")
       if records != rtree or missing or orphaned or mismatched_coordinates:
           raise SystemExit("Record/R*Tree counts did not match")
   finally:
       connection.close()
   '@
   $verify | & $python -B -
   if ($LASTEXITCODE -ne 0) {
       throw "Post-build SQLite verification failed"
   }
   ```

3. Start the local API and verify `/api/health`, then query the bounded
   `/api/worldwide/countries`, `/api/worldwide/aggregates`, and
   `/api/worldwide/records` endpoints with a world bounding box and each family
   selection. Confirm country filtering changes results and record responses
   never exceed 500 rows.
4. Open Worldwide mode at a low zoom and a detailed zoom. Confirm loading,
   empty, error, and completed states; test IPv4, IPv6, and country filters.
   Treat all displayed coordinates as approximate DB-IP associations.
5. Record the actual elapsed build time, final SQLite size, peak process
   working set (separately from `peak_memory_bytes`), and free-space change.
   Keep those measured production values for future capacity planning.

## 11. Rollback procedure

Before building, if the production index exists, preserve a same-volume copy:

```powershell
Copy-Item -LiteralPath `
  'D:\Project\location-to-ip-research\data\dbip-worldwide.sqlite3' `
  -Destination 'D:\Project\location-to-ip-research\data\dbip-worldwide.sqlite3.prebuild.bak'
```

If the build fails before replacement, the builder should leave the existing
index in place; verify it before retrying. If post-build checks fail, stop the
local API, copy the backup to a temporary file in `data`, validate that copy,
then replace the new index with the validated backup. Retain the failed new
index and build `.tmp` file for diagnosis; do not delete them until the
rollback is verified.

## 12. Recommendation and risks

**Safe to begin a controlled worldwide index build: yes, conditionally.**
The source and manifest are present, the target volume had substantial free
space at audit time, and fixture tests pass the builder's integrity, lock,
family, country, and failure-safety paths. The actual build command performs
the authoritative SHA-256 comparison before writing the index. Back up any
existing index, monitor disk and process memory, and verify the resulting
database before enabling worldwide use.

This is **not** a production plotting sign-off. Do not claim that worldwide
plotting works on production data until the index is built and its API/map
queries are exercised. Resolve or explicitly accept the missing local
basemap, aggregate truncation ambiguity, incomplete detailed-record paging,
and dataset provenance/attribution risks before relying on the dashboard for
complete geographic distributions.
