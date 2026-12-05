# Full DB-IP dataset validation

**Status:** Completed by streaming read  
**Date:** 2026-12-04  
**Duration:** 237.118 seconds (3 minutes 57 seconds)  
**Input:** `D:\Projects\spiderfoot-4.0\dbip-city-lite-2026-10.csv\dbip-city-lite-2026-10.csv`

## Results

| Check | Result |
|---|---:|
| Total records read | 7,786,864 |
| Valid records | 7,786,864 |
| Malformed rows | 0 |
| IPv4 records | 3,620,434 |
| IPv6 records | 4,166,430 |
| Invalid IP addresses | 0 |
| Mixed IPv4/IPv6 endpoint families | 0 |
| Reversed ranges | 0 |
| Invalid latitude/longitude values | 0 |
| Missing coordinates | 0 |
| Missing city | 82 |
| Missing region | 34,667 |
| Unknown country codes | `ZZ`: 18 |
| Duplicate ranges reported | 0 |
| Overlapping range rows reported | 0 |
| Out-of-order ranges | 0 |
| Overlap check complete | Yes |

The validator used Python's standard-library CSV and IP-address parsing. It
read records incrementally, used separate IPv4 and IPv6 range comparisons,
and did not expand any range into individual addresses or modify the source
CSV.

## Count limitations

- Duplicate detection compares only with the immediately preceding range of
  the same address family. The duplicate count is adjacency-limited and is
  not a global exact duplicate count.
- The overlap count represents range rows intersecting at least one earlier
  range, not all intersecting pairs. The file had no out-of-order range
  starts, so the implemented overlap check completed for this input.
- The validator's country-code check uses a bundled ISO alpha-2 list plus
  recognized special codes; `ZZ` is flagged as unknown by that check.

## Comparison with the first 100,000 records

The sample contained 100,000 IPv4 records and no IPv6 records. The full file
contains 3,620,434 IPv4 and 4,166,430 IPv6 records. Missing city values
increased from 2 in the sample to 82 overall; missing region values increased
from 114 to 34,667; unknown `ZZ` codes increased from 2 to 18. The observed
zero counts for malformed records, invalid IP/ranges, invalid coordinates,
and overlap candidates agree with the sample results.

## Interpretation and limitations

The completed run establishes that all rows passed the validator's implemented
structural, address-family, range-order, and coordinate-format/range checks.
It does not certify local-file provenance, licensing compliance, database
completeness, or geographic accuracy. Missing city/region values are
geographic completeness gaps. IP-geolocation records are approximate
associations and do not prove that an IP, device, user, or subscriber is
physically present at a coordinate.

See `full_dataset_validation_report.json` for machine-readable counts and
execution metadata. The manifest records the validation date and status.
