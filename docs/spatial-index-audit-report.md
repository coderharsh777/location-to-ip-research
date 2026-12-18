# SQLite R*Tree Spatial Index Audit

Audit scope: `src/location_ip_research/services/spatial_index.py` and
`docs/worldwide-explorer-implementation-report.md`. No index was built and no
source CSV full scan was performed.

## Summary

| Item | Rating | Finding |
|---|---|---|
| 1. Peak RAM on an 8 GB Windows laptop | WARNING | Streaming CSV logic is present, but peak OS memory is not measured and aggregate accumulation may grow substantially. |
| 2. Temporary/final disk requirements | WARNING | Disk needs are not empirically established; reserve substantially more than a rough 2-6 GB final estimate. |
| 3. Genuine CSV streaming | PASS | The builder reads the CSV one `csv.reader` row at a time and does not load row lists into memory. |
| 4. Interrupted-build resume/restart | PASS | It restarts safely without touching the existing final index; it does not resume an interrupted partial build. |
| 5. Duplicate/missing-record detection | PASS | Missing and invalid coordinates are separated, exact range/coordinate duplicates are counted, and both omitted classes are reported. |
| 6. IPv4/IPv6 range preservation | PASS | IP endpoints are stripped but otherwise preserved as source text, family is independently derived, and ranges are not expanded. |
| 7. R*Tree exact coordinate filtering | PASS | Record queries retain R*Tree candidate lookup and now add inclusive latitude and longitude predicates plus family filtering. |
| 8. Original CSV unchanged | PASS | The builder opens the CSV in read-only text mode and has no source-write operation. |
| 9. Safe rebuild | PASS | Rebuild uses an OS-held build lock, live manifest checksum verification, a temporary file, SQLite/schema/R*Tree validation, and atomic replacement. |
| 10. Documented root command | PASS | The command works when run from the repository root; the module's lightweight `--help` check passed. |

## Detailed audit

### 1. Peak RAM usage on an 8 GB Windows laptop — WARNING

The loop does not retain CSV rows. However, `tracemalloc` reports only Python
allocations traced by that mechanism and is not a Windows working-set or peak
private-memory measurement.

The larger risk is `aggregates`: six grid levels are accumulated for every
indexed row. Its dictionary size depends on unique grid cells and could grow
to millions of entries on the full dataset. Python dictionaries and lists can
consume substantially more than SQLite row storage. On an 8 GB laptop, the
likely successful state is probably bounded, but neither the peak OS RAM nor
the worst-case aggregate cardinality has been measured.

Recommendation: run with 8 GB or less of currently available RAM only after
freeing other applications, and do not claim a safe memory target until a
production build reports peak working set. The report's 64 KB fixture figure
must not be used as an estimate for the production dataset.

### 2. Temporary and final disk requirements — WARNING

The source is 692,751,220 bytes, or approximately 660.7 MiB. A realistic final
index estimate is approximately 2-6 GB, depending on text field length, SQLite
page use, R*Tree bloat, aggregates, and indexes. The temporary database and
the final database can coexist during replacement, and SQLite temporary storage
or platform page files may add to demand.

A conservative approval requirement is at least **12 GB free disk for the
build**, preferably 15-20 GB for the source, temporary database, final database,
and Windows filesystem overhead. This estimate is not empirical and must not
replace a measured production build.

### 3. CSV processing is genuinely streaming — PASS

`csv.reader(source, strict=True)` is iterated row by row, and no complete CSV
row list or candidate list is retained. Aggregates are the only large
in-memory structure. They are not CSV records and are bounded by distinct
grid-cell cardinality rather than the CSV record count, although that cardinality
is still substantial enough to measure.

### 4. Interrupted-build resume/restart — PASS

The builder writes `data/dbip-worldwide.sqlite3.tmp`, starts by deleting a stale
temporary file, and does not replace `dbip-worldwide.sqlite3` until the build
completes. An interrupted process leaves only an incomplete temporary database
and preserves an existing final database. A subsequent invocation deletes the
stale temporary file and restarts from source row 1.

There is no resume-from-row implementation. Progress is checkpointed to SQLite
only every 10,000 rows for the temporary database, but that partial `.tmp`
file is not reused.

### 5. Duplicate or missing-record detection — PASS

The exact duplicate constraint is:

`UNIQUE(ip_start, ip_end, latitude, longitude)`

This catches repeated identical range-and-coordinate tuples. It does not
detect every possible duplicate definition, and adjacent-only validation in
other project code is separate. The build report does distinguish duplicate
rows from malformed/omitted records.

Empty latitude or longitude is checked before numeric conversion and counted
as `missing_coordinates`. Non-empty malformed values and finite/range violations
are counted separately as `invalid_coordinates` and `invalid_records`.
Synthetic tests cover missing, malformed, duplicate, IPv4, IPv6, and boundary
records.

### 6. IPv4 and IPv6 ranges preserved exactly — PASS

The builder calls `ipaddress.ip_address` for validation and family detection.
It then stores `ip_start.strip()` and `ip_end.strip()` as text. It does not
expand or canonicalize the range. Empty IP fields are rejected as invalid.
Mixed families and reversed ranges are omitted. Surrounding whitespace is
removed, so raw whitespace is not preserved, but the address/range value is.

### 7. R*Tree exact coordinate filtering — PASS

The R*Tree is populated with point coordinates:

`(latitude, latitude, longitude, longitude)`

In the record API, the R*Tree result is selected through `id`, then the query
applies explicit inclusive `latitude >= ? AND latitude <= ?` and
`longitude >= ? AND longitude <= ?` predicates. Address-family filtering is
also applied. Synthetic boundary tests verify inclusive viewport behavior.

### 8. Original CSV remains unchanged — PASS

The builder opens the source with `"r"` and UTF-8-sig text mode. There is no
source write, truncate, rename, or delete operation. The source and final index
are separate paths.

The builder now hashes the live CSV in 8 MiB chunks before opening the
construction transaction and requires the result to match the manifest. The
verified SHA-256 is stored in metadata. The source is opened read-only.

### 9. Rebuild safely — PASS

The rebuild mechanism safely preserves the existing final database until the
temporary database is complete, and restarts stale temporary builds from source
without changing the original CSV.

The builder now provides:

- an OS-held build lock;
- live source checksum validation;
- a temporary `.sqlite3.tmp` database;
- SQLite integrity, required-table, schema-version, and R*Tree record-count validation;
- atomic replacement only after validation succeeds.

The `.sqlite3.tmp` and `.build.lock` files are ignored under `data/`.

### 10. Documented PowerShell command works from repository root — PASS

The repository-root command works with `src` added to `PYTHONPATH`, and the
module lightweight `--help` invocation passed. SQLite R*Tree support is
enabled in the current environment (`SQLite 3.45.1`, `ENABLE_RTREE=True`).

No final index is currently present.

## Lightweight tests performed

- Python source syntax compilation passed.
- Synthetic spatial index suite passed: 6 tests.
- Full Python suite passed: 79 tests.
- Node map/CSV suite passed: 15 tests.
- SQLite R*Tree support check passed.
- Source existence and size check passed: 692,751,220 bytes.
- Current index existence check passed: no `data/dbip-worldwide.sqlite3`.
- Module `--help` check passed from the repository root.
- Bounding-box and zoom helper checks passed.
- No CSV row scan or index build was performed.

## Exact safe PowerShell command after approval

Run from the repository root. This command requires at least 12 GB free space
on the drive containing the repository, verifies source/manifest presence,
sets an absolute source path, and exits if the disk threshold is not met.

```powershell
Set-Location 'D:\Projects\location-to-ip-research'

$source = Join-Path $PWD 'data\dbip-city-lite-2026-10.csv'
$manifest = Join-Path $PWD 'dataset_manifest.json'
$index = Join-Path $PWD 'data\dbip-worldwide.sqlite3'
$python = Join-Path $PWD '.venv-web\Scripts\python.exe'
$src = Join-Path $PWD 'src'

if (-not (Test-Path -LiteralPath $source -PathType Leaf)) {
    throw "Source CSV not found: $source"
}
if (-not (Test-Path -LiteralPath $manifest -PathType Leaf)) {
    throw "Dataset manifest not found: $manifest"
}
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "Project Python environment not found: $python"
}

$driveName = ([System.IO.Path]::GetPathRoot($PWD.Path)).Substring(0, 1)
$drive = Get-PSDrive -Name $driveName
if ($drive.Free -lt 12GB) {
    throw "At least 12 GB free disk space is required; $([math]::Round($drive.Free / 1GB, 2)) GB is available."
}

$env:PYTHONPATH = $src
& $python '-m' 'location_ip_research.services.spatial_index' `
    '--dataset' $source `
    '--manifest' $manifest `
    '--index' $index
$exitCode = $LASTEXITCODE
Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue
if ($exitCode -ne 0) {
    throw "Spatial index build failed with exit code $exitCode"
}
```
