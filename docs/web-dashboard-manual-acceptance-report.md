# Manual Browser Acceptance Report

## Status

**MANUAL_BROWSER_ACCEPTANCE_BLOCKED**

The local application and a real-data API search were verified, but the required browser viewport, interaction, screenshot, and downloaded-CSV checks could not be completed. Automated tests and API output do not substitute for those browser checks.

## Application and browser evidence

- Started the application with `.venv-web\Scripts\python.exe -m uvicorn web.backend.app:app --host 127.0.0.1 --port 8000`.
- `GET http://127.0.0.1:8000/api/health` returned HTTP 200 with `{"status":"ok"}`.
- The listening address was `127.0.0.1:8000`; it was not bound to a public interface.
- `GET http://127.0.0.1:8000/` returned HTTP 200 and served the dashboard and local assets.
- The Chrome accessibility tree showed the dashboard at a 1366-pixel-wide browser content area. A search was already in progress, so it was left undisturbed. This is an observation only, not a responsive-layout acceptance result.
- Integrated-browser access timed out while connecting over CDP. Computer Use could read the Chrome accessibility tree, but its screenshot capture was unavailable. No screenshots were captured, and no browser controls were operated.
- The application server remains running at `http://127.0.0.1:8000/` for the manual checks below.

## Real-data API and CSV serializer checks

One direct request was made to the local API for Karachi (24.8607, 67.0011), radius 5 km. No candidate IP address was contacted.

| Measurement | Result |
|---|---:|
| HTTP status | 200 |
| Search ID | `fae19b69-5391-4322-8b05-4d0d1e575307` |
| Total / returned candidates | 2,883 / 2,883 |
| IPv4 / IPv6 candidates | 2,139 / 744 |
| Truncated | No |
| Valid candidate coordinate pairs | 2,883 |
| Missing or invalid candidate coordinates | 0 |
| Distinct valid coordinate pairs | 61 |
| Engine processing time | 633.562 seconds |
| Request wall time | 634.846 seconds |

Coordinates were checked directly from the JSON response: candidate `latitude` and `longitude` values were numeric, finite, and within geographic bounds. This establishes API coordinate availability, not that the browser plotted every marker.

The production `csv-export.js` serializer was run against that saved API response. Its output had a UTF-8 BOM, contained all 2,883 retained candidate records, and every candidate field and repeated search metadata value matched the API result. This was a serializer-level comparison; the browser download button and downloaded file were not tested.

The response reported provenance status `PATH_UNAVAILABLE`. It also reported checksum verification as `verified`, while the release was inferred from the local filename and artifact provenance was not independently confirmed. The frontend provenance renderer displays status and selected provenance fields, not the `source_path` field.

The dataset file existed at the time of the request and measured 692,751,220 bytes. This task did not independently recompute its hash.

## Browser checks not completed

| Viewport | Result |
|---|---|
| 375 px | Not tested |
| 390 px | Not tested |
| 430 px | Not tested |
| 1366 px | Accessibility-tree observation only; visual and interaction checks not completed |
| 1920 px | Not tested |

Navigation behavior, form interaction, statistics rendering, Leaflet rendering, IPv4/IPv6 marker distinction, candidate popups, responsive overflow, and an actual browser CSV download remain unverified. Browser Network-panel inspection for external requests and tile requests was also not completed. No conclusion of offline browser operation is made.

No test suites were run as part of this manual-acceptance task. The preceding responsive-acceptance report records 13 web tests, 14 map/CSV tests, and 73 regression tests passing; those prior results are not browser evidence and were not rerun here.

## Manual Chrome DevTools steps

1. If needed, start the local server from the project root in PowerShell:

   ```powershell
   .\.venv-web\Scripts\python.exe -m uvicorn web.backend.app:app --host 127.0.0.1 --port 8000
   ```

2. Open `http://127.0.0.1:8000/` in Chrome. If the current page is still searching, let that request finish rather than submitting a duplicate search.
3. Open DevTools with **F12** and toggle the device toolbar with **Ctrl+Shift+M**. Use responsive mode and check these viewport widths, capturing a screenshot at each: 375, 390, 430, 1366, and 1920 pixels. Use representative heights such as 844, 844, 932, 900, and 1080 pixels respectively. Save evidence outside the repository.
4. At each width, verify navigation, search inputs and buttons, statistics, map sizing, candidate results, and CSV-export access. Confirm the page has no horizontal overflow with this Console expression:

   ```js
   ({ innerWidth, clientWidth: document.documentElement.clientWidth, scrollWidth: document.documentElement.scrollWidth })
   ```

   `scrollWidth` should not exceed `clientWidth`.
5. After a successful real-data result is visible, check that the search centre is distinct from candidate markers, IPv4 and IPv6 markers differ, both family tabs show their results, and candidate details match the API response. Confirm there is no basemap.
6. In DevTools **Network**, enable **Preserve log**, reload the dashboard, and inspect document, script, stylesheet, fetch/XHR, and image requests. Confirm the dashboard assets and API requests use the local origin, and that no external tile, font, CDN, or candidate-IP request is made. Distinguish application requests from browser-extension traffic.
7. Click the dashboard CSV export button. Parse the downloaded file as CSV (not by counting physical lines, since quoted fields can contain newlines), verify it contains all retained candidates rather than only the current tab/page, and compare its search metadata and records with the displayed API result. Confirm the file opens with a UTF-8 BOM.
8. To check failed-search preservation, first retain a successful result, switch DevTools Network throttling to **Offline**, and submit a valid new search. Confirm the prior result and map remain visible after the failure, then restore throttling to **No throttling**.
9. Record whether each check passes, fails, or was skipped, and capture screenshots outside the repository. Do not expose the dashboard beyond `127.0.0.1`.

## Files and integrity

- Created: `docs/web-dashboard-manual-acceptance-report.md`.
- No frontend, backend, discovery-engine, test, dataset, or manifest files were modified for this task.
- No files were staged or committed.
