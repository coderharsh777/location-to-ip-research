# Milestone 003 — NRO/RIR Delegated Statistics Evaluation

**Status:** `NRO_SOURCE_EVALUATION_COMPLETE_PERMISSION_NOT_ESTABLISHED`

**Evaluation scope:** Documentation-only assessment for possible future
Milestone 003 Phase 2 use. This evaluation does not approve a source,
download an artifact, authorize implementation, or authorize Phases 2–4.

## Executive summary

The NRO extended delegated statistics report is the leading candidate for a
dated, broad inventory of IPv4, IPv6, and ASN delegations. It can be useful
as allocation evidence, but it is not authoritative evidence of current routing,
end-to-end address use, retail ISP service, or physical location.

The existing project documentation describes NRO/RIR delegated statistics as
daily updated and covering IPv4 ranges, IPv6 ranges, and ASNs. This is enough
to establish the intended evidence category, but not enough to approve the
source. The matrix currently records the source as
`PENDING_CLARIFICATION`, and the operation-level implementation gate remains
closed.

The source could become an approved first external evidence source only after:

1. one exact dated report artifact is selected;
2. its report README, license, attribution, and reuse terms are verified;
3. download/query limits are established;
4. snapshot, cache, audit, derived-analysis, and publication permissions are
   documented;
5. the Pakistan and geographic-correlation use is included explicitly in the
   approval record; and
6. the project owner approves the exact source scope and operations.

No source-specific or operation-specific approval evidence is recorded in the
existing project documentation. Public report availability is not permission.

## Exact source/artifact candidates

### Official source category

The official source category documented in the project is **NRO RIR statistics**,
with the NRO described as coordinating the five Regional Internet Registries
and publishing an extended delegated report:

- NRO RIR statistics: `https://www.nro.net/about/rirs/statistics/`
- NRO/RIR organizations:
  `https://www.nro.net/about/rirs/`
- NRO delegated-statistics README:
  `https://www.nro.net/wp-content/uploads/nro-extended-stats-readme5.txt`

The README was described as unavailable during the existing review and remains
to be rechecked before a parser or parser contract is finalized.

### Exact artifact candidates

The existing project documentation identifies the following candidates:

| Candidate | Existing project reference | Intended role | Current evidence status |
|---|---|---|---|
| NRO extended delegated statistics report | NRO statistics page | Dated broad inventory of IPv4, IPv6, and ASN delegations | Format/version and exact downloadable filename are NOT_VERIFIED |
| NRO delegated-report README 5 | Linked README URL | Format/interpretation reference for the report | Direct retrieval was unavailable in the existing review; contents not independently verified |
| RIPE NCC delegated report mirror | `https://ftp.ripe.net/pub/stats/ripencc/delegated-ripencc-latest` | Dated RIPE NCC delegation record candidate | Mirror/reuse conditions and exact snapshot semantics NOT_VERIFIED |
| APNIC delegated report mirror | `https://ftp.ripe.net/pub/stats/apnic/delegated-apnic-latest` | Dated APNIC delegation record candidate | Mirror/reuse conditions NOT_VERIFIED; APNIC remains BLOCKED for geographic correlation |
| LACNIC delegated report mirror | `https://ftp.ripe.net/pub/stats/lacnic/delegated-lacnic-latest` | Dated LACNIC delegation record candidate | Terms and snapshot reuse NOT_VERIFIED |
| AFRINIC delegated report mirror | `https://ftp.ripe.net/pub/stats/afrinic/delegated-afrinic-latest` | Dated AFRINIC delegation record candidate | Terms and snapshot reuse NOT_VERIFIED |
| ARIN delegated report | No exact artifact or mirror URL is recorded in the existing project references | Dated allocation context for the ARIN registry | Exact artifact, terms, and licensing NOT_VERIFIED |

The NRO extended report is the preferred candidate for a Phase 2 first source
because it provides a combined dated registry inventory. The exact downloadable
filename, report version, checksum convention, snapshot timestamp semantics,
and content license are missing from the existing evidence.

Individual RIR mirrors must not be substituted for a missing NRO artifact or
for a registry-specific permission. For Pakistan, the relevant registry is
normally APNIC, but this project has no authority to make that conclusion
about source selection without the selected artifact and approved terms.
Because APNIC remains `BLOCKED`, Pakistan-candidate work must not use an
APNIC mirror or APNIC row as an approved geographic-correlation source.

## Data dictionary

The project implementation plan identifies the following delegated-report
fields to parse and validate:

| Field | Meaning | IPv4 | IPv6 | ASN |
|---|---|---:|---:|---:|
| `registry` | Contributing registry identifier, for example a RIR name or code | Required | Required | Required |
| `country_code_as_reported` | Two-letter or otherwise source-form registry country code | Record as reported | Record as reported | Record as reported |
| `resource_type` | Delegation family or resource type | `ipv4` | `ipv6` | `asn` |
| `start` | Start of the IPv4/IPv6 resource range or start ASN | IPv4 address or report start representation | IPv6 address or report start representation | First ASN number |
| `size` | Quantity represented by the resource row | IPv4 number of addresses | IPv6 prefix-size or address-count representation as defined by the exact report format | Number of ASNs |
| `allocation_date` | Source-reported allocation/delegation date | Record exact date | Record exact date | Record exact date |
| `allocation_status` | Allocation/delegation status | Validate and preserve | Validate and preserve | Validate and preserve |
| `opaque_id` | Optional registry opaque identifier, if included by the exact format | Preserve if permitted | Preserve if permitted | Preserve if permitted |
| `source_snapshot_id` | Local report identity derived from filename, report version, digest, or snapshot metadata | Required evidence metadata | Required evidence metadata | Required evidence metadata |
| `row_reference` | Report row number or stable row key | Required for errors/audit | Required for errors/audit | Required for errors/audit |

The data-model requires the normalized record to distinguish:

- `registry`;
- `resource_type: ipv4 | ipv6 | asn`;
- `range_or_asn`;
- `allocation_status`;
- `allocation_date`;
- `country_code_as_reported`;
- `source_snapshot_id`; and
- the shared evidence envelope.

The exact report header, delimiter, status vocabulary, date format, IPv6 size
semantics, ASN representation, country-code rules, and report version field
must come from the exact README or approved report documentation. They must
not be inferred from a conventional example.

### Registry identifiers

The project has identified the five RIR organizations as ARIN, APNIC, RIPE
NCC, LACNIC, and AFRINIC. The exact registry code list and authoritative
mapping are not independently established in this evaluation. The report's
registry identifier must be preserved exactly and should not be translated
into a geographic or operator identity.

### Country-code semantics

The report's country code is a source-reported registry field. It may reflect
the country or territory associated with an allocation record, but it does not
prove:

- physical address;
- current service location;
- endpoint location;
- subscriber location;
- allocation holder activity; or
- a retail ISP relationship.

Country codes must be recorded as `country_code_as_reported` and never inferred
from an IP, organization name, network size, or candidate location.

### Status and date semantics

The project plan requires parsing and validating status and date fields while
preserving snapshot date. The project data model recognizes statuses as
`allocated | assigned | reserved | available | other | unknown`, while the
actual source status vocabulary is exact-report-dependent.

The distinction is:

- allocation date: date reported for the delegation in the selected snapshot;
- snapshot/publication date: date or version of the report artifact;
- retrieval time: local UTC time of access, after implementation approval;
- source update time: only if provided by the artifact.

Missing or malformed dates must remain unknown or invalid. They must not be
filled from the report retrieval date or from the workstation date.

## Permission analysis

The source remains `PENDING_CLARIFICATION` in the existing permission matrix.
This result is based on the matrix and Phase 2 audit: public availability and
the existence of a report or mirror do not establish permission for retrieval,
processing, storage, derived geographic correlation, or publication.

No operation-level approval record exists for a selected artifact. The
aggregate permission for a future workflow must cover all required operations
and must fail closed if any one operation is absent or ambiguous.

### Update frequency and version identification

The existing research documentation states that NRO describes the extended
delegated report as updated daily and covering IPv4 ranges, IPv6 ranges, and
ASNs.

Documented facts:

- the report is described as daily updated;
- the report is a dated delegation snapshot;
- the project must preserve report filename, publication/snapshot date,
  report version/header, retrieval time, and attribution.

Unknown or unverified facts:

- exact report filename and URL;
- exact report version/header format;
- checksum or canonical snapshot identity;
- timezone and timestamp precision;
- publication timing and possible rerendering;
- whether all RIR contributions have the same freshness;
- whether rows can change retroactively;
- an archive/API policy;
- retention or caching policy.

Version identification must be based on the exact artifact metadata, not merely
the local download date.

## License and attribution requirements

No project approval or source license is established. The existing matrix says
the NRO report README and contributing RIR terms govern the data, but
dataset-specific licensing is not verified. It also says no blanket
redistribution license is established and that the NRO/RIR, report date,
filename, and row reference must be preserved.

Required checks before use:

- report-specific license or terms;
- contributing-RIR terms and whether they differ;
- attribution text or URL;
- permissible summary, derivative, and publication forms;
- whether row-level or report-level attribution is required;
- whether snapshots may be stored, copied, cached, or archived;
- whether third-party redistribution or public sharing is permitted;
- whether a special Pakistan or geographic-correlation restriction exists.

The project must not invent a Creative Commons license, public-domain
declaration, or reuse exception from public report access.

## Download and access conditions

Existing evidence establishes:

- a public NRO statistics page;
- a public report README link;
- public RIR mirror examples in the project references; and
- public availability is observed or documented.

The following are unknown or unverified:

- exact download URL for the selected NRO report;
- hosting or CDN behavior;
- host-level rate limits;
- download quotas;
- authentication requirements;
- update cadence from the exact artifact;
- checksum or integrity mechanism;
- permitted bulk download frequency;
- permitted local caching;
- permitted mirror or archive creation;
- whether repeated download, automated retrieval, or geographic-correlation
  use is explicitly allowed.

No download or HTTP request is authorized by this evaluation.

## Persistent storage and retention permissions

Persistent storage has not been approved. The existing matrix leaves snapshot
and archive retention terms unresolved. The operation-level gate requires
separate decisions for:

- raw report files;
- parsed normalized rows;
- in-memory or persistent caches;
- report checksum/digest metadata;
- audit and retrieval logs;
- historical snapshots;
- derived match and correlation records;
- publication-ready extracts or datasets.

No retention period or deletion/purge rule may be assumed. An exact approved
purpose and retention period must be recorded for the selected artifact.

## Derived-analysis and publication permissions

The matrix does not establish a blanket permission for derived analysis or
publication. Publication and redistribution need separate permission, even if
access and parsing are allowed.

Before publication, the project would need to determine whether it may publish:

- allocation ranges or row extracts;
- intersecting range results;
- country-code summaries;
- organization or allocation status summaries;
- report-derived maps or rankings;
- research reports or screenshots;
- source lineages and row references;
- cached or reconstructed snapshots.

An approved allocation lookup does not automatically approve public
republication of the report or analysis.

## Pakistan research applicability

For Pakistan candidate ranges, delegated statistics can provide only:

- historical or snapshot delegation context;
- registry and country-code metadata as reported;
- resource-family and inclusive range or ASN context;
- allocation status and date where supplied;
- a basis for comparing a candidate range to an allocation snapshot.

The data must not be presented as:

- Pakistan-based physical infrastructure;
- a Pakistani end-user network;
- evidence that an IP is assigned to the candidate location;
- evidence that a current operator serves the location;
- evidence of current routing;
- evidence of an ISP or subscriber relationship.

Pakistan applicability requires a regional and date-specific interpretation.
An old allocation may no longer correspond to current holders or use; a
present allocation may be internally reassigned or not directly connected to
the candidate city or region; and APNIC data remain blocked under the project
rules.

A safe future result may be limited to wording such as:

- `ALLOCATION_RECORD_MATCHED`;
- `resource was reported by [registry] in [snapshot]`;
- `country code was reported as PK`;
- `no claim is made about current routing or physical location`.

The existing geographic candidate is a separate approximate association. The
delegated record must not be merged with that association or converted into a
verified location.

## Limitations and risks

### Allocation versus use

An allocation record answers a registry delegation question, not a network
operation question. It does not prove who currently operates the resource,
advertises it, or serves a device.

### Reassignment and transfer

A snapshot can reflect a delegation to an organization without establishing
its retail use or downstream reassignment. It may become stale after transfers,
returns, splits, reallocations, or internal assignments.

### Country-code misuse

The country code is a source-reported allocation attribute. It is not a
standalone physical-location fact and must not be used to label a candidate
range as present in a city or country.

### Snapshot limits

Daily update does not mean minute-by-minute currentness or complete
operational status. A row from a historical snapshot must preserve that
snapshot date and must not be described as current.

### Range formatting

IPv4 and IPv6 sizes and report syntax must be parsed exactly. Invalid sizes,
noncanonical values, malformed dates, unknown statuses, and out-of-range
values must surface with row references. IPv4 and IPv6 must remain distinct,
and integer ranges must not be enumerated.

### Source independence

A NRO report is a report over RIR data. It must not be counted as independent
corroboration of a source that is merely derived from the same RIR registry
record. It is a separate evidence class, not a separate collection vantage.

## Relationship to RDAP and BGP evidence

| Evidence type | Primary question | What it does show | What it does not show |
|---|---|---|---|
| NRO/RIR delegated statistics | What resource was delegated, with status/date, in a dated RIR snapshot? | Allocation/delegation context and broad registry inventory | Current routing, holder operation, device location, retail ISP service |
| RDAP registration | What registration object is associated with a current or historical resource/autnum lookup? | Registry object, handles, entities, events, and returned range where terms permit | Global use, route observation, physical endpoint location, or that a registered holder serves the candidate |
| BGP routing evidence | What prefix did a collector observe being announced or withdrawn at a specified time? | Collector-scoped route visibility and origin observations | Physical location, global route visibility, subscriber service, or the recipient of an allocation |

Each record must remain separate. A NRO allocation match may agree, disagree,
or have no corresponding RDAP registration or BGP observation. These states
must not be silently resolved into one organization or ISP conclusion.

## Required approval evidence

Before implementation, a NRO/RIR delegated-statistics approval record must
identify:

1. decision owner;
2. evidence reviewed and review date;
3. exact official source and exact dated report/README version;
4. report publication/snapshot semantics;
5. permitted IPv4, IPv6, and ASN fields;
6. query or download pattern and rate behavior;
7. automated-download or bulk-download restrictions;
8. transient-processing permissions;
9. raw and normalized persistent-storage permissions;
10. snapshot, cache, and audit retention periods;
11. derived geographic-correlation permissions;
12. publication/redistribution permissions;
13. attribution and output wording obligations;
14. Pakistan and candidate-range use;
15. APNIC exclusion and handling of rows contributed by blocked registries;
16. invalid row and snapshot-failure behavior;
17. next-review or expiry date, if applicable.

Exact report terms and README text must be available in the approval evidence.
An official page, successful download, or public mirror does not replace this
record.

## Recommendation

**Recommendation: conditionally eligible as the first external evidence
candidate, but not approval-ready.**

The NRO report is conceptually suitable for a Phase 2 snapshot adapter because
it can provide dated IPv4, IPv6, and ASN allocation evidence and is explicitly
separate from routing and registration evidence in the project model.

However, its status must remain `PENDING_CLARIFICATION`. It is not a first
approved source until all operation-level permissions are documented. It should
be selected as a combined NRO artifact rather than any RIR mirror only if the
exact report and terms support the intended use.

No APNIC row or APNIC mirror may be used until the separate APNIC block is
resolved, regardless of whether the row appears in an NRO aggregate.

The safest initial implementation scope, if later approved, would be:

- one exact dated NRO report;
- read-only parsing of synthetic and licensed/approved fixtures;
- no live download;
- allocation evidence only;
- no geographic, routing, or ISP inference;
- strict snapshot and row provenance;
- no publication of raw or derived records without separate clearance.

This recommendation does not authorize that scope now.

## STOP conditions

Implementation or retrieval must stop if:

- the source status is not `APPROVED` or `APPROVED_WITH_LIMITS` for the exact
  operation;
- an exact report filename, publication date, and README/version cannot be
  identified;
- license, attribution, download, cache, or publication terms are missing;
- automated download or bulk-download limits are unknown;
- raw, parsed, cached, audit, or derivative storage lacks approval;
- derived geographic correlation or publication lacks approval;
- an APNIC row or mirror is used while APNIC remains `BLOCKED`;
- a row is presented as current, routed, actively used, or physically located;
- a country code is used as proof of physical location;
- retrieval time is substituted for allocation or snapshot date;
- an allocation, registration, and BGP observation are merged into one ISP
  or location claim;
- historical or missing data is described as evidence of present absence;
- source data is downloaded or requested without a later Phase 2 authorization.

Final status remains
`NRO_SOURCE_EVALUATION_COMPLETE_PERMISSION_NOT_ESTABLISHED`.
