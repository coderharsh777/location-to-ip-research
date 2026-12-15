# Web Dashboard Backend Implementation Report

**Status:** `WEB_BACKEND_IMPLEMENTATION_COMPLETE`

## Implementation

Created:

- `web/backend/__init__.py`
- `web/backend/app.py`
- `web/backend/schemas.py`
- `web/backend/services.py`
- `tests/web/test_geographic_discovery_api.py`
- `web/README.md`
- `docs/web-dashboard-backend-report.md`

Modified:

- `requirements-web.txt` to pin the compatible in-process test client and its
  dependencies.

No existing discovery-engine or milestone model code was changed. No existing
test file, dataset, or manifest was changed. The required `.gitignore` rules
were confirmed and left intact.

## API and response contract

`GET /api/health` returns `{"status":"ok"}`. It indicates only that the API
process responds; it does not claim the dataset is ready.

`POST /api/geographic-discovery` accepts:

```json
{
  "latitude": 0,
  "longitude": 0,
  "radius_km": 20
}
```

This request was exercised against the small synthetic CSV fixture. The
response is the `DiscoveryResult.as_dict()` structure, validated by the
response schema:

- Search and dataset fields: `search_id`, `latitude`, `longitude`,
  `search_radius_km`, `dataset_name`, `dataset_release_identifier`.
- Provenance: `provenance_status`, `source_provenance`. The provenance object
  contains `source_path`, `sha256`, `source_url`, `dataset_release_status`,
  `source_url_status`, `provenance_status`, `local_provenance_status`,
  `license_status`, `attribution_status`, and
  `checksum_verification_status`.
- Processing and counts: `processing_duration_seconds`, `records_examined`,
  `candidate_records_found`, `total_candidate_count`,
  `returned_candidate_count`, `ipv4_candidates`, `ipv6_candidates`,
  `skipped_missing_coordinates`, `skipped_invalid_coordinates`,
  `skipped_invalid_ip_ranges`, `skipped_malformed_rows`, and
  `records_outside_radius`.
- Truncation and candidates: `candidates_truncated` and `candidates`, with
  separate `ipv4` and `ipv6` candidate arrays. Candidate objects retain the
  engine's address range, geographic labels, distance, matching method,
  nested provenance, evidence limitations, and
  `result_label: "CANDIDATE_GEOGRAPHIC_ASSOCIATION"`.
- `geographic_accuracy_verified` remains `false`.

The fixture request returned 8 examined records, 3 candidate records (2 IPv4
and 1 IPv6), and 2 retained candidates (one in each family) with truncation
set to `true`. Skip counters and the synthetic manifest provenance were also
asserted in the test.

The engine's configured default candidate limit remains 10,000 and is not
user-controllable. `DiscoveryResult.as_dict()` does not serialize a
`candidate_limit` field, so the API does not invent one; returned counts and
truncation metadata remain the engine's serialized representation.

## Validation and file handling

- Request values use strict numeric types (booleans and numeric strings are
  rejected); coordinate and radius value validation remains in the engine's
  validators.
- Invalid coordinates/radius and missing or malformed request fields return
  HTTP 422.
- Missing dataset returns HTTP 503 rather than an empty success.
- Missing manifest status is returned from the engine (`MANIFEST_UNAVAILABLE`
  in the synthetic test); provenance is not promoted to verified.
- Unexpected discovery failures return a safe HTTP 500 response and are
  logged server-side without exposing exception details to the client.
- The engine singleton is configured from the backend source location to use
  `data/dbip-city-lite-2026-10.csv` and `dataset_manifest.json`. Because the
  core package uses a `src/` layout without an installation manifest, the
  backend adds that project-local source directory to this process's import
  path; no core module or global Python configuration is changed.

## Dependency and test results

`httpx2==2.18.1`, `httpcore2==2.18.1`, and `truststore==0.10.5` were pinned
for Starlette's `TestClient`; the installed Starlette marks legacy `httpx`
support as deprecated. Installation and validation used `.venv-web` only.
All 19 pinned environment packages match `requirements-web.txt`, and
`pip check` reported no broken requirements.

Backend tests, using `.venv-web`:

```text
Ran 10 tests
OK
```

Existing regression suite, using the normal project Python:

```text
Ran 73 tests
OK
```

Tests cover health, synthetic-fixture discovery, IPv4/IPv6 separation,
counts/skip metrics, provenance, truncation, invalid and boolean inputs,
missing dataset and manifest handling, and safe handling of unexpected
discovery errors. They do not connect to or probe candidate IP addresses.

## Dataset integrity and local-use security

The dataset and manifest were present and their SHA-256 values before and
after implementation matched:

```text
data/dbip-city-lite-2026-10.csv
28f4b1e7ddcf8d88768383d6b3140b4eac726b27448d1eb94a99a97637352711

dataset_manifest.json
7fd5c400cf12a3d8de62a66a0a52224234ce51c91f61a3c7a400a024a097eb98
```

The production-sized CSV was not searched during API tests; route behavior was
verified using the synthetic fixture.

The README's Uvicorn command binds to `127.0.0.1`. No persistent server was
started. The API adds no arbitrary URL fetching, shell execution, CORS policy,
candidate network connections, scanning, or external-source integration.
The dataset and `.venv-web/` remain excluded by the existing `.gitignore`
rules. No files were staged, committed, or pushed.

## Unresolved issues

None for this implementation. Returned geographic matches remain approximate
candidate associations, not verified device locations; truncated arrays are
not exhaustive.

## Final status

`WEB_BACKEND_IMPLEMENTATION_COMPLETE`
