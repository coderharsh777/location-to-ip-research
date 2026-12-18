# Geographic IP-range discovery

## Scope and usage

The discovery engine is independent of SpiderFoot and reads the headerless
DB-IP CSV incrementally. It compares each row's supplied coordinates with a
user-selected point, preserving the original IP start/end text and IPv4/IPv6
family. It does not expand ranges into individual addresses, infer missing
coordinates, perform network activity, or verify physical device locations.

The implementation uses only Python's standard library. The source layout is:

- `src\location_ip_research\services\distance_calculator.py` — coordinate,
  radius validation, and Haversine distance.
- `src\location_ip_research\services\ip_range_processor.py` — safe address
  parsing and same-family range validation without expansion.
- `src\location_ip_research\services\geographic_matcher.py` — one source row
  evaluation and candidate construction.
- `src\location_ip_research\services\discovery_engine.py` — streaming CSV
  orchestration and summary metrics.
- `src\location_ip_research\models\discovery_result.py` — dataset identity,
  candidate, and discovery result models.

Example from PowerShell (from the project root):

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
python -B -c "import json; from pathlib import Path; from location_ip_research.services.discovery_engine import DiscoveryEngine; r = DiscoveryEngine(Path(r'D:\Projects\spiderfoot-4.0\dbip-city-lite-2026-10.csv\dbip-city-lite-2026-10.csv'), Path('dataset_manifest.json')).discover(23.0225, 72.5714, 5); print(json.dumps(r.as_dict(), indent=2))"
```

`DiscoveryEngine.discover(latitude, longitude, radius_km)` returns a
`DiscoveryResult` with retained candidate records grouped into IPv4 and IPv6
categories and run metrics. Input rows are processed incrementally, but the
entire result is not retained: at most `candidate_limit` candidates are kept
(default **10,000**). Set `candidate_limit` when constructing
`DiscoveryEngine`; it must be a positive integer and booleans are rejected.
The engine continues scanning after the cap is reached and counts every
matching record. `total_candidate_count` reports all matches,
`returned_candidate_count` reports retained results, and `candidates_truncated`
is true when any candidates were not retained. The limit bounds retained
candidate memory, not the number of CSV records scanned.

The input file is opened read-only. CSV and file errors are surfaced to the
caller rather than converted to successful-looking empty results. Results
represent only records present in the selected dataset release; they do not
identify all IP ranges operating in an area.

## Distance and radius

The engine uses the Haversine great-circle distance with a mean Earth radius
of **6,371.0088 km**. Bounds are inclusive for coordinates and for matching
(`distance <= radius`). The default maximum radius is **500 km** to bound
unintended broad queries; callers may configure another positive finite limit
when constructing `DiscoveryEngine`. Radius must be finite, positive, and no
greater than that configured maximum.

The distance is between the submitted search coordinate and a coordinate in
the dataset. It is not a measurement of a network endpoint's actual position.

## Record treatment

Rows must have the eight positional fields documented in
`DATASET_VALIDATION.md`. A missing latitude or longitude is counted as a
missing-coordinate skip. Non-numeric, non-finite, or out-of-range coordinates
are counted separately as invalid-coordinate skips. No city or country
centroid is substituted.

IP endpoints are parsed using Python's `ipaddress` module. Mixed address
families, malformed addresses, and reversed ranges are skipped and counted.
Original endpoint strings are returned unchanged. IPv4 and IPv6 results remain
separate; no address expansion or cross-family conversion occurs.

Candidates use the label `CANDIDATE_GEOGRAPHIC_ASSOCIATION`. Available
continent, country, region, and city text is retained; missing labels remain
missing. `geographic_granularity` identifies the most detailed administrative
label present, not the precision or accuracy of the coordinate. Provenance
includes the manifest's dataset name/release, local path, recorded checksum,
source URL, release/source verification statuses, and license/attribution
status, along with a path status (`PATH_MATCH`, `PATH_MISMATCH`,
`PATH_UNAVAILABLE`, or `MANIFEST_UNAVAILABLE`). A path match means only that
the configured and manifest-recorded paths were available and normalized to
the same path; it does not independently prove dataset authenticity. The
checksum verification status is copied from the manifest. Discovery does not
recalculate the checksum or claim that checksum verification took place
during that search.

Every result includes processing duration, records examined, candidate
totals split by address family, and separate skipped counts for missing or
invalid coordinates, invalid ranges, and malformed rows.
Skip reasons are independent: a row with more than one defect contributes
to each applicable skip counter, so these counters are not necessarily
mutually exclusive.

Family candidate counts (`ipv4_candidates` and `ipv6_candidates`) are total
matches in that family, even if the global retention cap prevents some from
appearing in the corresponding returned list. The serialized
`candidates.ipv4` and `candidates.ipv6` arrays contain only retained results.

## Candidate Retention Order and Selection Bias

The engine retains the **first matching records encountered in dataset
order**. The candidate limit is global across IPv4 and IPv6; it is not applied
independently to each address family. If one family appears earlier in the
dataset, or its records are clustered before the other family, it may consume
most or all of the limit. Consequently, the IPv4/IPv6 mix in the retained
collections may not represent the distribution of all matching records.

The `ipv4_candidates` and `ipv6_candidates` summary counts represent all
matching records examined for each family, not only the retained candidates.
`returned_candidate_count` is the number of candidate records actually
retained across both families. `candidates_truncated: true` means the returned
candidate collections are incomplete. Downstream consumers must never
interpret truncated candidate arrays as exhaustive results; check both the
truncation flag and total counts.

Illustrative example only; these values are **not** an actual production
result:

```json
{
  "global_candidate_limit": 10,
  "ipv4_candidates": 8,
  "ipv6_candidates": 12,
  "total_candidate_count": 20,
  "returned_candidate_count": 10,
  "returned_candidates": {
    "ipv4": 10,
    "ipv6": 0
  },
  "candidates_truncated": true
}
```

In this example, IPv4 records appeared first and consumed the global limit.
Although all 20 matches were counted, the returned arrays contain only 10 of
them and do not show the actual family mix of all matches.

## Evidence limitations

DB-IP does not provide per-record geographic uncertainty radii in this input.
A point match means only that the dataset's coordinate falls within the
requested Haversine radius. City/region labels do not refine or validate that
coordinate. Dataset coordinates do not prove the physical location of an
endpoint, and a result is not proof that an IP range, device, user, or
subscriber is physically within the requested area. The engine does not
calculate a confidence percentage or claim geographic accuracy.

The CSV was supplied to the student by their professor/teacher, establishing
the local handoff. DB-IP is identified as the original publisher from dataset
information, but the teacher's original download history is unverified. The
October 2026 release remains inferred from the filename. Discovery does not
resolve these uncertainties; confirm the original download history and review
the vendor's current terms before distributing derived results.

## Performance and future indexing

CSV rows are parsed one at a time, so input-row memory use does not scale with
the 692 MiB CSV size. Retained candidate-object memory is capped by
`candidate_limit`; the engine still scans all records and counts all matches
after reaching that cap. Results can therefore be truncated, and callers must
check `candidates_truncated` and `total_candidate_count` rather than assuming
the returned arrays contain every match. The engine keeps the external
`discover(...) -> DiscoveryResult` service boundary separate from CSV
iteration so a local indexed backend can later implement the same search
contract. No database is created or imported by this milestone.

The engine reports run duration and record/candidate/skip counts. Performance
should be measured on the target Windows 10 machine and actual search scope;
no full production dataset search is claimed by the synthetic test suite.

## Future API proposal (not implemented)

No Flask application or existing HTTP endpoint was found in the project.
When a web layer is approved, a compatible locally hosted endpoint could be:

```text
POST /api/geographic-discovery
Content-Type: application/json

{"latitude": 23.0225, "longitude": 72.5714, "radius_km": 5}
```

The handler should validate the request, call the independent discovery
service, return the structured result, and surface validation/IO errors with
appropriate client/server responses. Since each request scans the CSV, a
future dashboard may need a background-job interface rather than blocking a
web request. Do not add this endpoint to SpiderFoot or replace existing
application behavior.

## Tests

Run all unit tests from PowerShell:

```powershell
Set-Location 'D:\Projects\location-to-ip-research'
python -B -m unittest discover -s tests -v
```

Tests use synthetic CSV data and do not access the production CSV, external
websites, SpiderFoot, or network services.
