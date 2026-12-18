# DB-IP dataset validation

## Scope and separation

This project is maintained separately from SpiderFoot. The initial local
research input is:

`D:\Projects\spiderfoot-4.0\dbip-city-lite-2026-10.csv\dbip-city-lite-2026-10.csv`

The validator does not change this dataset or the existing Karachi experiment
files. It does not discover geographic prefixes, contact targets, or start
SpiderFoot scans.

## Dataset structure

The input is a headerless CSV. The observed eight positional fields are:

1. `ip_start` — inclusive starting IPv4 or IPv6 address.
2. `ip_end` — inclusive ending IPv4 or IPv6 address.
3. `continent` — continent code.
4. `country` — country code.
5. `region` — region/state text, which may be empty.
6. `city` — city text, which may be empty.
7. `lat` — latitude in decimal degrees.
8. `lon` — longitude in decimal degrees.

Names and interpretations are inferred from a bounded sample and the existing
derived Karachi file headers; the source CSV itself has no header. The
`dataset_manifest.json` file keeps these observations separate from facts that
remain unverified, including whether the local file is the vendor release
suggested by its filename.

## Validation methodology

`src\location_ip_research\dataset_validator.py` uses only Python's standard
library. It reads `csv.reader` rows incrementally and never accumulates input
records. The default CLI sample limit is 100,000 rows. `--sample-limit N`
sets another positive limit; `--full` reads to EOF.

For each correctly sized row, it checks:

- Exactly eight positional fields.
- Parsable IP addresses, same address family, and non-reversed inclusive
  endpoints.
- Latitude within -90..90 and longitude within -180..180.
- Missing continent/country/region/city values and missing coordinates.
- Country codes against the ISO alpha-2 set plus common special codes; `ZZ`,
  malformed codes, and codes not in those sets are reported as unknown.
- IPv4 and IPv6 record counts.
- Duplicate ranges and overlapping ranges within each address family.

The streaming overlap check assumes each family's range rows are sorted by
start address and tracks the maximum endpoint seen so nested earlier ranges
are not missed. If an out-of-order row is seen, it reports the ordering issue
and marks the overlap check incomplete for that family; it does not silently
claim global overlap detection for unsorted input. The validator reports
findings and does not rewrite, normalize, or expand ranges. A reported
full-file read is not equivalent to a certification that the source data is
accurate or geographically true.

The completed full-file run also reports exact-range duplicates only when the
same range is immediately preceded by an identical range of the same family.
This count is adjacency-limited, not a global exact duplicate count. The
overlap count is the number of range rows found to intersect at least one
earlier range, not the number of all intersecting pairs.

## Full validation result

On 2026-12-04, `--full` read all 7,786,864 CSV rows in 237.118 seconds
(3 minutes 57 seconds). All rows had eight fields and passed the implemented
IP, address-family, range-order, and coordinate checks:

- IPv4 records: 3,620,434; IPv6 records: 4,166,430.
- Malformed rows, invalid IP addresses, mixed families, reversed ranges,
  invalid coordinates, and missing coordinates: 0 each.
- Missing city values: 82; missing region values: 34,667.
- Unknown country codes: `ZZ` (18).
- Reported duplicate ranges: 0 (adjacency-limited).
- Reported overlapping range rows: 0; out-of-order ranges: 0. The overlap
  check completed for this input.

Compared with the first 100,000 rows, the complete file includes 4,166,430
IPv6 records (none appeared in that initial sample). Missing city and region
counts increased from 2 and 114 in the sample to 82 and 34,667, respectively;
`ZZ` increased from 2 to 18. The sample and full-file zero counts for malformed
records, invalid ranges, invalid coordinates, and observed overlaps agree.

These are structural and range-validation findings, not proof of source
provenance, completeness of real-world IP allocations, or geographic
accuracy. Coordinates and city/region associations remain approximate
database claims and do not establish physical device location.

## IPv4 and IPv6 handling

Each endpoint is parsed with `ipaddress.ip_address`. IPv4 and IPv6 are counted
separately and compared as integer endpoints only within their own family.
Mixed-family endpoints and reversed ranges are invalid. No address range is
expanded to its individual IP addresses. The validator's internal range
ordering check resets naturally by tracking the previous range separately for
IPv4 and IPv6.

## Dataset provenance and license

The manifest records the local file size and SHA-256 and keeps inferred or
unconfirmed claims distinct. The local CSV was supplied to the student by
their professor/teacher (`SUPPLIED_BY_TEACHER`). This confirms the immediate
handoff, not the teacher's original download history. DB-IP is identified as
the original publisher from the dataset information; whether DB-IP supplied
this exact file and the exact original download history remain unverified.
The `2026-10` release identifier is inferred from the filename and is not
independently confirmed. The SHA-256 is verified against the recorded
baseline; this byte-integrity check does not authenticate the publisher or
release.

The official [DB-IP IP to City Lite page](https://db-ip.com/db/download/ip-to-city-lite)
describes the Lite dataset as monthly and licensed under CC BY 4.0 with
attribution. It requires a DB-IP attribution/link in a web application that
displays or uses results. This does **not** by itself prove that the
teacher-supplied local file came from DB-IP or establish its license coverage.
Confirm the original download history and retain vendor release/attribution
evidence before distributing source data or derived outputs. Free download is
not an assumption of unrestricted redistribution.

The dashboard implements the visible **IP Geolocation by DB-IP** attribution
link to [https://db-ip.com](https://db-ip.com), including responsive desktop
and mobile styling. This implementation addresses the dashboard display
requirement; it does not verify the teacher's original download history or
settle all license and redistribution obligations.

The CSV's latitude and longitude values are approximate geographic
associations. They do not verify a physical location of an IP address, device,
subscriber, or individual.

For the detailed status distinction and evidence needed to verify the local
artifact, see [DB-IP attribution and provenance](db-ip-attribution-and-provenance.md).

## Known limitations

- The filename suggests a 2026-10 release but does not independently verify it.
- The source CSV has no header, and the local directory has no adjacent
  license, README, metadata, or checksum file.
- A bounded sample and tail inspection are not full dataset validation.
- City/region labels and coordinates are approximate database associations.
  They do not prove an IP address, device, user, or subscriber is physically
  located at a coordinate or within a requested radius.
- The observed eight fields contain no ASN or ISP field. Those require a
  separate source and separate provenance.
- Unknown-country reporting uses a bundled ISO alpha-2 list and a small set
  of recognized special codes. Review reported codes against vendor metadata
  rather than treating this check as an authoritative country assignment.
- For non-sorted input, overlap reporting is explicitly marked incomplete.

## Windows 10 instructions

The observed development environment is Windows 10 Pro (build 19045), Python
3.11.9, Git 2.51.1, and Nmap 7.98. Nmap is not needed for this milestone.
DuckDB is not installed and no package was installed. The validator and tests
use only the Python standard library.

The Location-to-IP validator and its tests passed on Python 3.11.9. This does
not certify SpiderFoot 4.0 on this interpreter: several SpiderFoot
requirements are absent from the current environment, and `pip check`
reported existing global-environment conflicts involving FastAPI,
`pydantic-settings`, Pydantic, and `python-dotenv`. SpiderFoot's README states
Python 3.7+, but its pinned dependency ranges include older packages such as
`cryptography<4` and `pyOpenSSL<22`. Do not install those into the shared
Python environment; verify SpiderFoot compatibility in a separate,
Windows-created virtual environment before integration.

An isolated environment can be created without installing packages:

```powershell
Set-Location 'D:\Projects\location-to-ip-research'
python -m venv .venv
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

The source directory is not automatically placed on `sys.path` when invoking
the module from the project root. For direct CLI use, set `PYTHONPATH` for the
current PowerShell session:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
.\.venv\Scripts\python.exe -B -m location_ip_research.dataset_validator `
  'D:\Projects\spiderfoot-4.0\dbip-city-lite-2026-10.csv\dbip-city-lite-2026-10.csv' `
  --sample-limit 100000
```

PowerShell activation is optional; when wanted, use
`.\.venv\Scripts\Activate.ps1`. The project has no third-party runtime
dependency, so do not run `pip install` for this milestone.

To run a full validation scan, explicitly use `--full`. It reads the whole
file sequentially and can take time and disk I/O; no full validation is
claimed until it finishes. Do not use the full option as a substitute for
provenance checks.

## Benchmark design

`src\location_ip_research\benchmark.py` compares:

1. Python standard-library streaming CSV parsing and validation.
2. DuckDB's CSV reader, if DuckDB is already installed and explicitly
   selected.

Both use a 100,000-record default sample; use `--sample-limit N` for another
bounded sample. `--full` reads to EOF and should be used only when the operator
intends to run the full sequential benchmark. DuckDB reads through an
in-memory connection and does not create a persistent database or import
table. If DuckDB is unavailable, the benchmark reports it as skipped and
installs nothing.

The report includes elapsed time, rows processed, error count, Python traced
peak allocations, and sampled process working-set peak when the Windows API
is available. A 50 ms working-set sample can miss brief peaks; the Python
traced figure does not include every native allocation. Compare results under
the same file, sample/full scope, machine state, and storage conditions.

Run the bounded benchmark from PowerShell:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
.\.venv\Scripts\python.exe -B -m location_ip_research.benchmark `
  'D:\Projects\spiderfoot-4.0\dbip-city-lite-2026-10.csv\dbip-city-lite-2026-10.csv' `
  --engine both --sample-limit 100000
```

No dataset-engine import or full-dataset benchmark is part of the synthetic
test run.
