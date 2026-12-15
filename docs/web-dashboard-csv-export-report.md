# Web Dashboard CSV Export Report

## Status

`WEB_DASHBOARD_CSV_EXPORT_COMPLETE`

## Implementation

The dashboard exports the most recent successful API response retained in
browser memory. Export does not trigger discovery or another network request.
It serializes every retained candidate in both `candidates.ipv4` and
`candidates.ipv6`, independent of the selected family tab and visible page.
The current result remains displayed after export. A failed subsequent search
does not replace it; an empty successful result disables export.

The CSV columns, in stable order, are:

1. `search_id`
2. `search_latitude`
3. `search_longitude`
4. `search_radius_km`
5. `dataset_name`
6. `dataset_release_identifier`
7. `geographic_accuracy_verified`
8. `candidates_truncated`
9. `total_candidate_count`
10. `returned_candidate_count`
11. `address_family`
12. `ip_start`
13. `ip_end`
14. `continent`
15. `country`
16. `region`
17. `city`
18. `latitude`
19. `longitude`
20. `distance_km`
21. `matching_method`
22. `geographic_granularity`
23. `evidence_limitations`
24. `result_label`

These are fields present in the backend result. Missing optional values produce
empty cells; evidence-limitations arrays are represented as JSON text. The
export uses UTF-8 with a BOM, CRLF row endings, standard CSV quoting, and a
descriptive `.csv` filename based on the search ID or a timestamp.

## CSV safety and interpretation

Cells containing commas, quotes, line breaks, or control characters are quoted
and embedded quotes are doubled. Untrusted text beginning with spreadsheet
formula characters (`=`, `+`, `-`, or `@`), including after leading whitespace
or control characters, is prefixed with an apostrophe. Numeric values and
legitimate IP range values are not altered.

Export is disabled before a successful search and when there are no retained
candidates. A truncated result remains exportable, but the dashboard warns
before export that the CSV includes retained candidates only and is not
exhaustive. The file preserves the candidate classification and
`geographic_accuracy_verified` status. Candidate geographic associations are
not verified physical device or subscriber locations.

## Changed files

- `web/frontend/index.html` — export button, status region, and CSV utility
  script reference.
- `web/frontend/app.js` — retained-result export state, button availability,
  download flow, and user feedback.
- `web/frontend/csv-export.js` — browser-side CSV serialization, formula
  neutralization, and filename generation.
- `web/frontend/styles.css` — export-button and feedback styling.
- `tests/web/test_csv_export.cjs` — focused CSV behavior and safety tests.
- `tests/web/test_dashboard_routes.py` — static CSV utility route assertion.
- `web/README.md` — export usage and limitations.
- `docs/web-dashboard-csv-export-report.md` — this report.

No discovery engine, milestone model, dataset, manifest, backend route, or
global Python package was changed for this task.

## Verification

- Node CSV tests: **7 passed**.
- Web backend/asset route tests in `.venv-web`: **13 passed**.
- Frontend JavaScript syntax checks (`app.js`, `csv-export.js`): **passed**.
- Existing regression suite in the normal Python environment: **73 passed**.
- Browser interaction checks confirmed initially disabled state, enabled state
  after a non-empty result, disabled state after an empty result, filename and
  truncation warning, preservation after a failed later search, and no
  additional API request on export. A captured UTF-8 Blob contained both IP
  families and all 53 retained candidates (51 IPv4 and 2 IPv6).
- The dataset and manifest SHA-256 values were unchanged:
  - DB-IP CSV: `28f4b1e7ddcf8d88768383d6b3140b4eac726b27448d1eb94a99a97637352711`
  - Manifest: `7fd5c400cf12a3d8de62a66a0a52224234ce51c91f61a3c7a400a024a097eb98`
- `.gitignore` continues to exclude `.venv-web/` and
  `data/dbip-city-lite-2026-10.csv`. No files were staged, committed, or
  pushed.
- No external services or candidate IP addresses were contacted.

The global Python environment was not modified. Its existing global FastAPI /
Pydantic combination still fails a diagnostic FastAPI import with
`ImportError: cannot import name 'IncEx' from 'pydantic.main'`; web tests and
the dashboard environment use `.venv-web`, and no global-package workaround
was attempted.

## Known limitations

The export is limited to candidates retained by the discovery engine. It does
not contain omitted candidates when a result is truncated, and it does not
authenticate dataset provenance or establish the physical location of any
device or subscriber. Export requires a browser session with a successful
non-empty result; results are not persisted across page reloads.
