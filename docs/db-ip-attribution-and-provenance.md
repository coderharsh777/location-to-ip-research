# DB-IP Attribution and Dataset Provenance

## Summary

The dashboard now displays the required attribution text and links it to
[DB-IP](https://db-ip.com):

> IP Geolocation by DB-IP

It remains visible in the fixed dashboard layout on desktop and mobile. This
documents attribution in the web interface; it does **not** verify the
teacher's original acquisition history or independently confirm the release.

## Dataset identity and evidence

| Claim | Current evidence | Status |
|---|---|---|
| Dataset name | `DB-IP Lite IP to City` in `dataset_manifest.json` | Manifest metadata |
| Release `2026-10` | Filename `dbip-city-lite-2026-10.csv` | Inferred from filename; not independently verified |
| Local file provenance | Student confirms the professor/teacher supplied the CSV directly for this project | `SUPPLIED_BY_TEACHER`; this establishes the local handoff only |
| Original publisher | DB-IP, identified from the dataset information | Publisher identified; exact original download history unverified |
| Source URL | [DB-IP IP to City Lite download page](https://db-ip.com/db/download/ip-to-city-lite) | Official publisher information; not evidence of this file's exact download history |
| SHA-256 | `28f4b1e7ddcf8d88768383d6b3140b4eac726b27448d1eb94a99a97637352711` | Verified against the recorded baseline; value left unchanged |
| Dataset license | DB-IP Lite is identified as CC BY 4.0 in the official dataset information | License coverage for this exact teacher-supplied copy is not independently authenticated |
| Dashboard attribution | Visible footer text and DB-IP link, covered by dashboard route tests | Implemented; does not imply overall redistribution compliance |

### Checksum versus provenance

A SHA-256 checksum identifies file bytes. Verification against the recorded
baseline confirms that the local file matches the recorded value. It does not
establish DB-IP's original download path, which exact vendor release supplied
the bytes, or whether the teacher's copy has independently documented
license coverage. The teacher-to-student handoff is confirmed; the teacher's
original download history is not.

To establish provenance, retain documentary evidence tied to this exact local
artifact—for example, the original vendor download record/release notice and
an authoritative vendor checksum if one is published—and compare that
evidence with the file. Do not mark the original download history or release
independently verified based only on the teacher handoff, filename, format, or
matching manifest hash.

## License and attribution

DB-IP identifies DB-IP Lite as licensed under the
[Creative Commons Attribution 4.0 International license](https://creativecommons.org/licenses/by/4.0/).
The official [DB-IP Lite page](https://db-ip.com/db/download/ip-to-city-lite)
requires attribution, including a DB-IP link, in a web application displaying
or using the data.

The dashboard footer uses the exact visible attribution **IP Geolocation by
DB-IP**, linked to `https://db-ip.com`. The hyperlink is not an embedded
resource and is not fetched merely by loading the dashboard. No remote map
tiles or dataset downloads are introduced by this attribution.

Visible dashboard attribution is not a blanket determination of license
compliance for every redistribution, export, screenshot, report, or other
derived use. Confirm applicable terms and attribution requirements for each
distribution context, especially while provenance of the local copy remains
unconfirmed.

## Geographic interpretation

DB-IP latitude and longitude values are approximate geographic associations.
They are not verified locations of an IP address, device, user, subscriber, or
individual. A plotted point or range must not be presented as proof of
physical presence at that coordinate.

## Manifest and file handling

- The manifest's release identifier remains `2026-10` with status
  `inferred_from_local_filename`.
- Local file provenance is recorded as `SUPPLIED_BY_TEACHER`.
- DB-IP is identified as the original publisher from dataset information;
  exact original download history remains unverified.
- The manifest records SHA-256 verification against the recorded baseline.
- The existing SHA-256 value was not changed.
- The manifest now records that dashboard attribution is implemented while
  full license compliance remains unverified.
- No dataset was downloaded, replaced, or modified for this change.
