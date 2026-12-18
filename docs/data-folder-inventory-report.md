# Project Data Folder Inventory Report

**Status:** `DATA_FOLDER_INSPECTION_COMPLETE`

**Inspection scope:** Read-only recursive inspection of
`D:\Projects\location-to-ip-research\data` and documented comparison with
`dataset_manifest.json` and Git status.

**Verified observations** are facts established by direct file inspection or
Git commands. **Assumptions** are interpretations that cannot be established
from the inspected files alone.

## 1. Inspection Summary

- The `data` directory exists and contains 7 files.
- It contains no nested subdirectories.
- The directory is flat.
- A 692,751,220-byte DB-IP City Lite-style CSV is present.
- Its SHA-256 exactly matches the existing `dataset_manifest.json` value.
- The three Karachi-derived CSV files have header rows and eight columns.
- `karachi_cidr.txt` is a CIDR text list.
- `karachi.py` and `lookup.py` are identical Python utility copies.
- No `.gitignore` file exists in the project root.
- All seven `data` files are currently untracked in Git.
- No file was modified during this inspection.

## 2. Folder Structure

```text
data/
├── dbip-city-lite-2026-10.csv
├── karachi.py
├── karachi_cidr.txt
├── karachi_ip_ranges.csv
├── karachi_ipv4.csv
├── karachi_ipv6.csv
└── lookup.py
```

No nested directories were found.

## 3. File Inventory

| Filename | Extension | Size bytes | Size MB / GB | Type | Likely purpose | Classification |
|---|---|---:|---:|---|---|---|
| `dbip-city-lite-2026-10.csv` | `.csv` | 692,751,220 | 692.751 MB; 0.645175 decimal GB; 660.659 MiB | Headerless comma-separated IP-geolocation data | Full DB-IP Lite-style city/range dataset | Dataset |
| `karachi_ip_ranges.csv` | `.csv` | 169,280 | 0.169280 MB / 0.161 MiB | Headered comma-separated IP range data | Karachi-oriented IPv4 and IPv6 range results | Derived dataset |
| `karachi_ipv4.csv` | `.csv` | 127,316 | 0.127316 MB / 0.121 MiB | Headered comma-separated IPv4 range data | Karachi-oriented IPv4 result subset | Derived dataset |
| `karachi_ipv6.csv` | `.csv` | 42,019 | 0.042019 MB / 0.040 MiB | Headered comma-separated IPv6 range data | Karachi-oriented IPv6 result subset | Derived dataset |
| `karachi_cidr.txt` | `.txt` | 77,309 | 0.077309 MB / 0.074 MiB | Plain-text CIDR list | Karachi-oriented IPv4 or other CIDR extraction | Derived data/list |
| `karachi.py` | `.py` | 1,585 | 0.001585 MB / 0.002 MiB | Python source | Loads the DB-IP CSV and performs IP lookup | Utility script |
| `lookup.py` | `.py` | 1,585 | 0.001585 MB / 0.002 MiB | Python source | Loads the DB-IP CSV and performs IP lookup | Utility script |

The MB values above use decimal MB (`bytes / 1,000,000`). MiB values use
binary MiB (`bytes / 1,048,576`).

## 4. Dataset Identification

**Verified:**

- `dbip-city-lite-2026-10.csv` is present in the `data` folder.
- It is the same 692,751,220-byte size recorded in `dataset_manifest.json`.
- Its SHA-256 is:
  `28f4b1e7ddcf8d88768383d6b3140b4eac726b27448d1eb94a99a97637352711`.
- This hash exactly matches `dataset_manifest.json`.
- The first few records have the eight-field DB-IP-style structure:
  `ip_start, ip_end, continent, country, region, city, lat, lon`.

**Assumption:**

- The filename and manifest infer a 2026-10 DB-IP release, but this has not
  been independently verified from an adjacent vendor README or provenance
  metadata.
- The main file is a DB-IP Lite-style city dataset, based on the filename,
  manifest, and observed structure.

The main dataset should not be treated as verified physical location data.
The existing project documentation defines these records as approximate
geographic associations.

## 5. CSV Structure Analysis

### Main DB-IP CSV

- **Header row:** No. The first record is a data record:
  `0.0.0.0,0.255.255.255,ZZ,ZZ,,,0,0`.
- **Columns:** 8.
- **Column names:** No names are encoded in the file. The existing project
  manifest and documented Karachi-derived headers provide the likely names:
  `ip_start`, `ip_end`, `continent`, `country`, `region`, `city`, `lat`, `lon`.
- **Delimiter:** Comma.
- **Encoding:** Determinable as non-BOM, ASCII-compatible UTF-8 for the
  inspected sample. The existing project validation also treats the file as
  standard-text CSV.
- **BOM:** Not present in the inspected sample.
- **Full size:** 692,751,220 bytes.
- **Existing validated record count:** The existing project report states
  7,786,864 records. This report did not reload the full file into memory.

**Small sample:**

```text
0.0.0.0,0.255.255.255,ZZ,ZZ,,,0,0
1.0.0.0,1.0.0.255,OC,AU,Queensland,South Brisbane,-27.4767,153.017
1.0.1.0,1.0.3.255,AS,CN,Fujian,Wenquan,26.0998,119.297
1.0.4.0,1.0.7.255,OC,AU,Victoria,Narre Warren,-38.0268,145.301
1.0.8.0,1.0.15.255,AS,CN,Guangdong,Guangzhou,23.1317,113.266
1.0.16.0,1.0.16.255,AS,JP,Tokyo,Chiyoda,35.6916,139.768
```

### Karachi combined range CSV

- **Header row:** Yes.
- **Columns:** 8.
- **Column names:** `ip_start`, `ip_end`, `continent`, `country`, `region`,
  `city`, `lat`, `lon`.
- **Data rows:** 2,402, inferred from 2,403 total lines including the header.
- **Delimiter:** Comma.
- **Encoding:** ASCII-compatible UTF-8, with no evidence of a BOM.
- **Small sample:**

```text
ip_start,ip_end,continent,country,region,city,lat,lon
5.62.35.0,5.62.35.255,AS,PK,Sindh,Karachi,24.8608,67.0104
14.192.130.0,14.192.130.255,AS,PK,Sindh,Karachi,24.8608,67.0104
14.192.132.0,14.192.132.255,AS,PK,Sindh,Karachi,24.8608,67.0104
27.96.94.0,27.96.94.255,AS,PK,Sindh,Karachi,24.8608,67.0104
```

### Karachi IPv4 CSV

- **Header row:** Yes.
- **Columns:** 8.
- **Column names:** `ip_start`, `ip_end`, `continent`, `country`, `region`,
  `city`, `lat`, `lon`.
- **Data rows:** 1,952, inferred from 1,953 total lines including the header.
- **Delimiter:** Comma.
- **Encoding:** ASCII-compatible UTF-8, with no evidence of a BOM.
- **Small sample:** Identical in structure to the first records of the combined
  Karachi range CSV above.

### Karachi IPv6 CSV

- **Header row:** Yes.
- **Columns:** 8.
- **Column names:** `ip_start`, `ip_end`, `continent`, `country`, `region`,
  `city`, `lat`, `lon`.
- **Data rows:** 450, inferred from 451 total lines including the header.
- **Delimiter:** Comma.
- **Encoding:** ASCII-compatible UTF-8, with no evidence of a BOM.
- **Small sample:**

```text
ip_start,ip_end,continent,country,region,city,lat,lon
2001:470:18f4::,2001:470:18f4:ffff:ffff:ffff:ffff:ffff,AS,PK,Sindh,Karachi,24.8607,67.0011
2001:470:289f::,2001:470:289f:ffff:ffff:ffff:ffff:ffff,AS,PK,Sindh,Karachi,24.8607,67.0011
2001:470:49b8::,2001:470:49b8:ffff:ffff:ffff:ffff:ffff,AS,PK,Sindh,Karachi,24.8607,67.0011
```

### Text and Python files

`karachi_cidr.txt` is a one-CIDR-per-line text file. The first values are
IPv4 `/24`, `/22`, and `/23` entries; encoding appears ASCII-compatible UTF-8.

`karachi.py` and `lookup.py` are both 1,585 bytes and have identical SHA-256
values:
`17695ae6e8fb0e69889e35677a443ecab393e98bf9f1b843dc10cf089c566ffd`.

The scripts use `pandas` to load `dbip-city-lite-2026-10.csv` from the current
working directory and perform in-process IP lookup. This purpose is observed
from direct source inspection. Loading the full CSV with pandas may require
substantial memory.

## 6. Dataset Integrity Information

**Verified by this inspection:**

- Main DB-IP SHA-256:
  `28f4b1e7ddcf8d88768383d6b3140b4eac726b27448d1eb94a99a97637352711`.
- Main DB-IP file size:
  `692751220` bytes.
- The hash and size match `dataset_manifest.json`.
- The existing full-validation report records 7,786,864 rows read and all
  implemented structural/range checks passed.

**Not verified by this inspection:**

- Teacher's original DB-IP download history and exact vendor release identity.
- Adjacent license or README at the local copy.
- Compliance of this copy with the DB-IP Lite attribution requirement.
- Geographic accuracy or physical endpoint location.

No file was modified, renamed, copied, or downloaded.

**Subsequent provenance confirmation (2026-12-17):** The student confirmed
that their professor/teacher supplied the local CSV directly for the project.
This confirms the local handoff only; it does not verify how the teacher
obtained the file or independently confirm its DB-IP release. The recorded
SHA-256 remains a content check against the manifest baseline.

## 7. Existing Manifest Comparison

| Item | Existing manifest | `data` copy | Comparison |
|---|---|---|---|
| Filename | `dbip-city-lite-2026-10.csv` | Same filename | Match |
| Size | 692,751,220 bytes | 692,751,220 bytes | Exact match |
| SHA-256 | `28f4b1e7ddcf8d88768383d6b3140b4eac726b27448d1eb94a99a97637352711` | Same | Exact match |
| Release | Inferred 2026-10 | Filename suggests 2026-10 | Consistent, not independently confirmed |
| Manifest original path | SpiderFoot directory | Project `data` directory | Different location |
| Header/layout | Headerless, 8 fields, as observed | Headerless, 8-field sample | Consistent |
| License | CC BY 4.0 status, local coverage unverified | No adjacent license/README visible | Local coverage remains unverified |

The data file in `data` is byte-for-byte identical to the manifest-recorded
SHA-256 artifact, but the manifest's original path is different. A checksum
match establishes content identity with the earlier recorded copy only to the
extent the manifest evidence is trustworthy.

## 8. Git Ignore Status

**Verified:**

- No `.gitignore` file exists at the project root.
- `git check-ignore` produced no matching ignore rule.
- `git status --short --untracked-files=all -- data` lists all seven files as
  untracked.

Therefore, the 692.751 MB DB-IP CSV and the other `data` files are not
currently excluded and can be staged by Git or accidentally included in a
commit.

No `.gitignore` file was modified.

## 9. Potential Issues

1. **Large untracked dataset:** The 660.659 MiB main CSV is not Git-ignored.
   It could create repository-size or transfer problems.
2. **Duplicate utility scripts:** `karachi.py` and `lookup.py` are byte-identical.
   One may be redundant.
3. **Derived data duplication:** Karachi ranges, IPv4, IPv6, and CIDR exports
   overlap in purpose and may become stale independently.
4. **Pandas memory footprint:** The utility scripts load the entire DB-IP CSV
   into memory, unlike the project's streaming validator and discovery engine.
5. **Missing provenance metadata:** No adjacent license, README, vendor file,
   or checksum companion is present in `data`.
6. **No `.gitignore`:** The data directory can be committed without an explicit
   repository rule.
7. **Geographic overinterpretation risk:** Derived Karachi files preserve
   approximate IP-geolocation associations, not verified device locations.
8. **Scripts assume a working-directory-relative filename:** `lookup.py` and
   `karachi.py` use `dbip-city-lite-2026-10.csv`, while the actual file may
   be accessed through the project `data` directory.

No nested directories, archive files, or unexpected file types were found
beyond the listed seven files.

## 10. Recommendations for Dashboard Integration

1. Do not load the full DB-IP CSV directly in a dashboard request. Reuse or
   implement a bounded, streaming backend pattern.
2. Add a clear data-release and provenance panel. Distinguish filename
   inference, checksum verification, and geographic accuracy.
3. Preserve IPv4/IPv6 separation and the existing candidate-truncation
   metadata.
4. Label all dashboard results `CANDIDATE_GEOGRAPHIC_ASSOCIATION`, not
   “device location” or “verified endpoint location.”
5. For dashboard startup, prefer an indexed/backend search implementation only
   after approval; do not add an index or database in this inventory task.
6. Exclude or gate the large CSV and derived datasets through repository policy
   before dashboard deployment.
7. Do not expose raw derived Karachi ranges as proof of active IP use,
   physical presence, subscriber location, or ISP service.
8. Keep `lookup.py` and `karachi.py` as developer utilities unless the project
   decides to remove or consolidate duplicate scripts.
9. Add dataset/license attribution and a link to the project manifest in any
   future display that uses the source.
10. Before deployment, retain evidence for the teacher's original DB-IP
    download history and verify the local copy's license/attribution status.

Final status:

`DATA_FOLDER_INSPECTION_COMPLETE`
