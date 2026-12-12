# Milestone 003 — Phase 2 Implementation Readiness Review

**Status:** `PHASE_2_READINESS_REVIEW_COMPLETE_IMPLEMENTATION_NOT_AUTHORIZED`

**Review scope:** Documentation-only readiness assessment. No external source
was accessed, no report or API was queried, no credential was used, and no
source adapter or test was created.

## 1. Current Milestone 003 completion status

Milestone 003 Phase 1 is accepted only for offline synthetic implementation:
evidence structures, family-aware range primitives, synthetic fixtures, and
offline model/range tests. Its acceptance status remains
`PHASE_1_ACCEPTED_WITH_DOCUMENTED_GIT_TRACEABILITY_LIMITATION`.

The Phase 2 preparation work has completed design and documentation:

- a source permission audit was created;
- NRO/RIR delegated statistics were evaluated;
- a future NRO parser contract was designed;
- the source matrix and operation-level implementation gates remain in effect;
- no source permission status was changed.

Phase 2 is therefore in a documentation-preparation state, not an
implementation-authorized state. No source in the current matrix is approved
for the project's intended geographic-correlation use.

## 2. Phase 2 objectives and boundaries

The implementation-plan objective for Phase 2 is a snapshot adapter that reads
one permitted dated NRO/RIR extended report, parses its resource rows, records
snapshot and attribution metadata, and emits allocation evidence separate from
route evidence.

Phase 2 is explicitly blocked until:

- the selected NRO/RIR artifact and exact report README are identified;
- source format and license are verified;
- exact operation-level permissions are documented;
- an approval record is recorded in the source permission matrix;
- the project owner separately approves implementation.

Allowed by future approval:

- parsing an approved local report snapshot;
- synthetic or recorded licensed fixtures;
- IPv4, IPv6, and ASN normalization;
- inclusive family-aware range comparison;
- separate allocation and geographic-candidate evidence records.

Not authorized now:

- external report download or HTTP access;
- live RDAP or BGP lookup;
- source adapters or transport code;
- dependencies or credentials;
- caches or persistent source data;
- derived geographic correlation;
- publication or redistribution;
- APNIC data access or processing;
- any Phase 3 or Phase 4 work.

Public availability of an NRO page or report is not permission.

## 3. Source-by-source permission blockers

| Source | Research/design completed | Permission status | Evidence still required | Operations not authorized | Conditions for future implementation |
|---|---|---|---|---|---|
| IANA RDAP bootstrap | Bootstrap purpose and IPv4/IPv6/ASN URL classes documented | `PENDING_CLARIFICATION` | IANA reuse, storage, attribution, snapshot, derivative, and publication terms | IANA retrieval, bootstrap caching, snapshot storage, publication | Exact terms decision, artifact/version scope, operation-level approval record |
| ARIN RDAP | Intended low-volume resource/autnum use documented | `PENDING_CLARIFICATION` | ARIN intended RDAP, retention, derived-result, and republication terms | RDAP query, transient processing, storage, derived analysis, publication | Exact endpoint policy, query volume/rate, fields, retention, attribution, and approval record |
| APNIC RDAP/Whois | Geographic restriction and unresolved RDAP applicability documented | `BLOCKED` | Mandatory written determination covering RDAP, geographic correlation, storage, derived use, and publication | All access, processing, caching, storage, and geographic use | Explicit written APNIC permission; otherwise permanent project exclusion |
| AFRINIC RDAP | Scope and fail-closed matrix state documented | `NOT_REVIEWED` | Current RDAP-specific terms and documented owner approval for every operation | All queries, downloads, processing, storage, derived use, and publication | Terms review plus operation-level approval evidence |
| LACNIC RDAP | Scope and fail-closed matrix state documented | `NOT_REVIEWED` | Current RDAP-specific terms and documented owner approval for every operation | All queries, downloads, processing, storage, derived use, and publication | Terms review plus operation-level approval evidence |
| RIPE NCC RDAP | Low-volume use, query limits, and reuse questions documented | `PENDING_CLARIFICATION` | Proposed query/retention/derived/publication scope and Terms/AUP treatment | RDAP query, bulk reuse, cache/storage, derived or public publication | Terms/AUP decision, personal-data controls, field minimization, retention, attribution, and approval record |
| NRO/RIR delegated statistics | Source evaluation and parser contract completed | `PENDING_CLARIFICATION` | Exact report artifact, README, license, format, download, retention, derived, and publication rights | Report download, parser implementation, snapshot storage, geographic correlation, publication | Exact report/README, format semantics, operation-level approval, project-owner authorization |
| RIPE RIS | Feed and MRT research, provenance requirements, and beacon rules documented | `PENDING_CLARIFICATION` | Exact artifact/API terms, limits, reuse, retention, and publication | Live feed connection, MRT download, archive storage, derived publication | Exact artifact, source terms, quota/rate, beacon handling, provenance, retention, and approval record |
| RouteViews | Archive and collector requirements documented | `PENDING_CLARIFICATION` | Exact artifact terms, update cadence, download limits, attribution, retention, and reuse | Archive download, MRT processing, cache/mirror, publication | Exact artifact/license, limits, collector scope, retention, and approval record |
| RIPEstat | Derived API and lineage/dependency risks documented | `PENDING_CLARIFICATION` | Per-call terms, upstream lineage, quota, retention, derived and publication rights | API calls, response storage, derived correlation, publication | Selected data-call approval, lineage/deduplication evidence, attribution, and project approval |
| PeeringDB | Optional context role and AUP restrictions documented | `PENDING_CLARIFICATION` | API/bulk-use scope, cache, retained fields, derived use, and publication | API use, local copy, bulk transfer, cache, public reuse | AUP decision and written/project approval for each operation |
| CAIDA AS Rank/resources | Optional topology role and exact-artifact need documented | `NOT_REVIEWED` | Exact dataset, README, terms, snapshot, retention, attribution, and publication | Dataset access, storage, derived use, publication | Exact artifact terms and project-owner approval |
| BGP.tools | Operational exclusion and missing legal/technical evidence documented | `PENDING_CLARIFICATION` | Legal entity, API contract, quota, freshness, lineage, license, retention, and redistribution | API access, scraping, caching, derived use, publication | Public terms/license verification and explicit project approval; otherwise excluded |

No source is to be promoted to `APPROVED` or `APPROVED_WITH_LIMITS` solely
from this review.

## 4. NRO delegated-statistics readiness

### Research/design completed

The NRO source evaluation and parser contract define:

- the candidate NRO artifact category;
- allocation, not routing, semantics;
- normalized IPv4, IPv6, ASN record fields;
- inclusive range representation;
- status and date separation;
- malformed and unknown-format outcomes;
- APNIC fail-closed behavior;
- snapshot, row, attribution, and evidence provenance requirements.

### Permission status

NRO/RIR remains `PENDING_CLARIFICATION`.

### Evidence still required

Implementation requires the exact official report artifact and README, verified
format version, license/attribution terms, download policy, snapshot identity,
retention policy, derived-analysis permission, and publication permission.
IPv4 size, IPv6 prefix/quantity, ASN quantity, status vocabulary, date format,
and report header semantics remain unresolved.

### Operations not authorized

No report download, live or offline snapshot ingest, persistent storage,
cache, derived geographic matching, or publication is authorized.

### Conditions for future implementation

Future implementation may begin only after an approved exact artifact is
selected and its README/license, format, snapshot, operation-level permissions,
and project-owner approval are all recorded. Synthetic parser tests may be
created only through a separate approval; the design contract is not itself
test implementation permission.

## 5. RDAP readiness

RDAP remains blocked for implementation. IANA bootstrap is needed to discover
the responsible registry, but IANA bootstrap terms are themselves
`PENDING_CLARIFICATION`. Bootstrap approval would not clear a RIR service.

RIPE NCC RDAP has some documented query controls, but retention and reuse
remain unresolved. ARIN and the remaining RIR rows require service-specific
terms decisions. APNIC is blocked. AFRINIC and LACNIC are not reviewed.

No live RDAP request, IANA lookup, registry allowlist implementation, redirect
handling, or RDAP fixture contract test is authorized.

## 6. BGP/Routing evidence readiness

RIPE RIS and RouteViews have research/design coverage, but both remain
`PENDING_CLARIFICATION`. RIPEstat is a derived service and cannot be treated
as independent evidence from RIS or RouteViews unless upstream lineage is
verified. BGP.tools is excluded while its API and terms are unknown.

No live feed, WebSocket connection, MRT download, archive mirror, or source
adapter may be implemented. Future use must preserve:

- source and upstream lineage;
- collector and peer;
- observed prefix and origin set;
- RIB, announcement, withdrawal, or derived type;
- observation and retrieval timestamps;
- RIS beacon status;
- artifact or API reference;
- terms status and attribution.

No missing or unobserved route may be described as global absence.

## 7. APNIC, AFRINIC and LACNIC restrictions

### APNIC

APNIC remains `BLOCKED`. Its Whois restrictions expressly concern geographic
mapping; applicability to RDAP is unresolved and must not be assumed. An
aggregate NRO report containing APNIC rows cannot bypass the block.

### AFRINIC

AFRINIC remains `NOT_REVIEWED`. All queries, downloads, transient processing,
persistent storage, derived analysis, and publication are prohibited pending
owner approval and evidence.

### LACNIC

LACNIC remains `NOT_REVIEWED`. All queries, downloads, transient processing,
persistent storage, derived analysis, and publication are prohibited pending
owner approval and evidence.

No APNIC, AFRINIC, or LACNIC data may be accessed or processed for this
Milestone 003 task.

## 8. Required operation-level approvals

Before any selected source integration is enabled, the project needs a
separate approval record for each exact source and operation:

1. **Query/retrieval:** endpoint or artifact, purpose, volume, pace, and limits.
2. **Transient processing:** parsing, normalization, temporary caching, logs,
   and in-memory use.
3. **Persistent storage:** raw, normalized, cache, snapshot, audit, and derived
   record storage.
4. **Retention:** duration and deletion or purge behavior.
5. **Derived analysis:** geographic matching, aggregation, profiling, or
   evidence correlation.
6. **Publication/redistribution:** reports, extracts, screenshots, datasets,
   API output, or source records.

An approval record must identify the decision owner, evidence reviewed,
restrictions, review date, expiry or next review, terms/license/README or
written clarification, and exact attribution requirements.

One operation's approval does not imply approval for another. Public access or
successful download does not satisfy any operation.

## 9. Data retention, attribution and publication requirements

No source-specific retention period is approved. Raw payload, normalized rows,
cache, report snapshot, audit log, and derived result retention must be
separate decisions.

The evidence model requires:

- exact source name;
- source URL or artifact reference;
- source record/row reference;
- snapshot or report identity;
- retrieval timestamp only when authorized;
- observation/snapshot time where supplied;
- terms status and permission record reference;
- attribution text or `UNKNOWN`;
- limitations and verification status.

Publication is not authorized unless the exact record type, derivatives,
attribution, and redistribution scope are approved. Allocation or BGP evidence
must not be presented as physical location or ISP service. Country codes must
remain source-reported values.

## 10. Security and provenance requirements

Future source integrations must fail closed for:

- absent or ambiguous permission;
- unknown report format;
- missing snapshot identity;
- missing required provenance;
- APNIC or unsupported registry rows;
- malformed source payload;
- unallowlisted redirect or source host;
- missing terms or attribution;
- unsafe range, ASN, status, or date interpretation.

Security controls include bounded HTTP timeouts and response sizes, strict
schema and address validation, allowlisted source origins, constrained
redirects and ports, approved request pacing, and no socket connection to
candidate IP addresses.

The evidence model must keep Milestone 002 candidate geography separate from
allocation, registration, routing, and operator evidence. It must preserve
multiple values, conflicts, truncation, source timestamps, and errors rather
than resolving them arbitrarily.

Sensitive contact data must be minimized. Caches and logs must follow approved
retention and access controls.

## 11. Dependencies and unresolved questions

### Current dependencies

- existing Python standard-library range and evidence contracts;
- existing Milestone 001/002 models and behavior;
- documented data model and parser contract;
- source permission matrix and operation-level gate.

### Unresolved dependencies

- exact NRO report filename and official README;
- report version/header and field semantics;
- IPv4/IPv6/ASN size/status/date formats;
- license, attribution, download, retention, and publication terms;
- exact NRO approval owner and review process;
- RDAP source and registry selection;
- RIPE/RouteViews exact artifact selection;
- RIPEstat upstream lineage;
- MRT parser compatibility and third-party license, if later needed;
- Windows/Python compatibility and dependency security review;
- no implementation dependency is approved in this phase.

No dependency installation or package selection is needed for the current
readiness decision.

## 12. Explicit go/no-go decision

**NO-GO.**

Phase 2 is not implementation-ready.

The documentation and parser contract are complete, but the implementation
plan is blocked by missing permissions, unresolved report format, incomplete
license and attribution evidence, absent retention decisions, and missing
operation-level approval records.

NRO/RIR may remain a conditional first external evidence candidate for future
review. It does not become approved merely because it was evaluated or
described.

RDAP and BGP phases remain separately blocked. APNIC remains blocked, AFRINIC
and LACNIC remain not reviewed, and no external evidence source is authorized
for implementation.

## 13. Recommended next steps

1. Keep all source and phase statuses unchanged.
2. Obtain project-owner scope and permitted output for a future source review.
3. Obtain the exact official NRO report and README for later authorized review.
4. Verify report format, license, attribution, access, retention, derivation,
   and publication conditions.
5. Create an operation-level approval record for each exact operation.
6. Resolve APNIC separately only with an explicit written determination.
7. Review RIPE NCC, ARIN, AFRINIC, and LACNIC RDAP terms independently.
8. Select one or more RDAP/BGP sources only after separate approval.
9. Update the source permission matrix only when documented approval evidence
   exists.
10. Begin code or tests only after the project owner grants a separate Phase 2
    authorization and the selected source passes its fail-closed gate.

## Final readiness decision

**`PHASE_2_READINESS_REVIEW_COMPLETE_IMPLEMENTATION_NOT_AUTHORIZED`**
