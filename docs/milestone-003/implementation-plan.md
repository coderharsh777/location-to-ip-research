# Milestone 003 — Implementation Plan

**Status:** Proposed only. The design has approval with conditions; this
document does not authorize implementation. A separate explicit project-owner
approval is required after the gates below are satisfied.

## Documentation-only authorization boundary

This documentation change does **not** authorize implementation, source
retrieval, dataset acquisition, test execution against live services, or
production readiness. No application code, dependency, SpiderFoot
configuration, DB-IP dataset, test suite, or operational integration may be
changed or enabled solely by this plan.

Phase 1 may receive separate project-owner approval as **offline-only
development using synthetic fixtures**. Offline approval does not approve
any later phase or any live source operation.

Until the source-specific gates in this plan and
[source-permission-matrix.md](./source-permission-matrix.md) are satisfied,
the project remains blocked from live integration. Phases 2, 3 and 4 are
blocked independently; completion of Phase 1 does not clear those phases.

## Operation-level permission gate

Approval must be evaluated and fail closed for each operation, not merely for
the source name:

- **Query:** whether network or local queries are permitted, for which
  endpoint/artifact, query volume, rate, and purpose.
- **Transient processing:** whether received or locally loaded data may be
  parsed, normalized, cached temporarily, logged, or used in memory.
- **Persistent storage:** whether any raw, normalized, derivative, cache,
  snapshot, or audit record may be retained, and for how long.
- **Derived analysis:** whether correlation, aggregation, profiling, matching,
  or publication of derived results is permitted.
- **Publication or redistribution:** whether source records, extracts,
  derivatives, reports, screenshots, datasets, or API output may be shared.

The aggregate permission for a workflow is the intersection of the
operation-level permissions. If any required operation is missing, ambiguous,
restricted, expired, or unsupported by evidence, the workflow must stop with
the relevant source adapter disabled. A public endpoint or successful download
is not evidence of permission.

Each approval record must identify:

1. decision owner;
2. evidence reviewed;
3. exact intended operations;
4. restrictions and exclusions;
5. review date and next-review/expiry date, if applicable; and
6. applicable source terms, AUP, license, artifact documentation, or written
   clarification.

The APNIC source remains excluded from geographic correlation until explicit
written clarification/permission has been recorded. It must not be replaced
with another RIR or inferred to permit RDAP geographic use.

## Phase 0 — Source terms and source selection gate

**Purpose:** Do not build against sources whose access/use is unclear.
Phase 0 source review and unresolved-source blocking does not prevent a
separate project-owner approval for offline-only Phase 1 development. Phase 1
may proceed under the synthetic-fixture scope below even when Phases 2, 3 and
4 remain blocked by source permissions.

Tasks:

1. Reopen current source terms, AUP, API docs and dataset-specific README at
   implementation time.
2. Resolve and record each applicable source row in
   [source-permission-matrix.md](./source-permission-matrix.md); no adapter
   may be enabled while its status is `PENDING_CLARIFICATION`, `BLOCKED`, or
   `NOT_REVIEWED`.
3. Obtain APNIC written clarification/permission before using APNIC
   Whois-derived data, including RDAP unless expressly excluded, for this
   geographic-candidate correlation workflow. Do not silently substitute a
   different RIR's data.
4. Enforce the RIPE Database Terms and AUP together. Ordinary query counts
   are unlimited only subject to reasonable use; separately enforce the
   published personal-data caps (1,000 per 24 hours per IP/account, 20,000
   per 24 hours per proxy IP) and three simultaneous connections. This does
   not authorize bulk extraction or reuse.
5. Confirm ARIN, LACNIC and AFRINIC terms for the intended query, retention,
   derived result and publication scope.
6. Confirm reuse/attribution for RIS, RouteViews and the specific CAIDA
   datasets. Do not equate public download with a reuse license.
7. Exclude BGP.tools until public API/terms/freshness are verifiable.
8. Select one initial registration source and one or two BGP observation
   sources. Keep all other adapters optional.
9. Document RIPEstat upstream lineage and deduplication against direct RIS
   and RouteViews before treating any records as independent evidence. Follow
   [bgp-evidence-independence.md](./bgp-evidence-independence.md).
10. Obtain explicit owner approval of selected sources, retention, output
    wording, and terms decisions before any implementation begins.

Acceptance:

- Selected source URLs, terms versions/accessed date, allowed query pattern,
  retention, redistribution/attribution obligations, and rate behavior are
  documented.
- Any unresolved prohibited/approval-required source is excluded.

## Phase 1 — Evidence and range contracts (offline-only)

**Approval scope:** This phase may be approved separately for offline-only
development using synthetic fixtures. It must not introduce or enable live
source integration.

Phase 1 must contain no HTTP client, live API call, source-specific retrieval
adapter, external dataset download, live RDAP lookup, live BGP lookup,
service credential, or production source credential. Synthetic fixtures must
be local and source-independent. Phase 1 testing must use synthetic local
fixtures and pure in-memory fakes only; it must not add network transport,
source-specific retrieval, HTTP behavior, external data access, or adapter
code for RDAP or BGP sources.

Tasks:

1. Implement proposed evidence envelope and separate allocation,
   registration, ASN, BGP observation, and operator-context models.
2. Implement UTC timestamp parsing and validation for synthetic evidence.
   Preserve source text and precision; do not infer missing observation time.
   Generate no freshness or evidence-quality evaluator in Phase 1.
3. Reuse existing IP range parsing and create interval-overlap functions
   operating on inclusive endpoints.
4. Add candidate reference metadata including parent search counts and
   `candidates_truncated`.
5. Establish source-independent JSON fixtures. No HTTP calls, network
   transport, external retrieval, or source-specific adapter contract tests.

Acceptance:

- IPv4 and IPv6 cannot be mixed in comparison.
- Boundary-equal intervals match; adjacent non-overlapping intervals do not.
- CIDR evidence must pass `ipaddress.ip_network(value, strict=True)`; reject
  noncanonical input and preserve the original text.
- The five range relations are classified exactly as `EXACT_PREFIX_MATCH`,
  `EXACT_RANGE_MATCH`, `PREFIX_CONTAINS_CANDIDATE`,
  `CANDIDATE_CONTAINS_PREFIX`, or `PARTIAL_RANGE_INTERSECTION`.
- Every intersecting BGP prefix is retained separately with its interval,
  origins and source/time provenance; see
  [bgp-prefix-intersection.md](./bgp-prefix-intersection.md).
- Large IPv6 intervals are handled without enumerating addresses.
- Missing, redacted, invalid and error responses remain distinct.
- Truncated Milestone 002 input cannot be represented as complete.

## Phase 2 — Delegated-statistics snapshot adapter (offline files)

**Status: BLOCKED.** This phase is not cleared by offline Phase 1 approval.
No source adapter or live or downloaded snapshot may be implemented until
the applicable NRO/RIR source permission, operation permissions, and
approval record are complete.

Tasks:

1. Choose one permitted dated NRO/RIR extended report.
2. Parse report version/header and resource types, dates, status, family,
   start and size.
3. Record filename, publication/snapshot date, retrieval time and applicable
   terms/attribution.
4. Keep allocation evidence separate from route evidence.

Acceptance:

- Synthetic IPv4, IPv6 and ASN rows pass.
- Invalid sizes, dates, statuses, and out-of-range values are surfaced with
  row references.
- Snapshot date is preserved; no “current route” claim is emitted.

## Phase 3 — RDAP adapter (low-volume, terms-cleared queries only)

**Status: BLOCKED.** This phase may not proceed until individual RIR source
permission and every applicable operation-level permission are documented.
This includes the APNIC gate. No RDAP query or IANA bootstrap lookup may be
sent from implementation work.

Tasks:

1. Implement IANA bootstrap lookup for IPv4, IPv6 and ASN as permitted.
2. Use HTTPS allowlisted registry endpoints; validate redirects/referrals.
3. Add the approved registry RDAP endpoint contract tests in this phase.
   For an approved IP lookup, send the IP address as a parameter to the
   approved registry endpoint. Never connect to, probe, scan, or otherwise
   treat the candidate IP address as a live target.
4. Query network/autnum resources and normalize only required fields.
5. Preserve source record URL, handles, returned range, events, retrieval
   time, status, raw result digest and errors.
6. Add bounded timeouts, response size cap, rate policy and retry handling.

Acceptance:

- Offline recorded fixtures test success, no-result, redaction, redirect,
  429, 5xx, timeout, malformed JSON and bootstrap failures.
- No query is sent to a candidate IP address.
- No bulk database download or cache is introduced without source permission.
- Human-reviewed service terms are recorded before any live lookup.

## Phase 4 — BGP observation adapter

**Status: BLOCKED.** This phase may not proceed until the selected BGP
source/artifact and all operation-level permissions are documented. No live
BGP lookup, archive download, feed connection, or source-specific retrieval
implementation is authorized here.

Tasks:

1. Begin with one feed/archive format selected from RIPE RIS or RouteViews.
2. Decide whether the implementation consumes a service JSON API or parses
   MRT files. A third-party MRT library requires separate dependency/license
   and Windows 10/Python compatibility review.
3. Add the selected BGP source adapter contract tests in this phase.
4. Preserve collector, peer (if supplied), prefix, origin set, AS path (if
   retained), observation timestamp, retrieval timestamp and event type.
5. Tag RIS beacons and do not treat them as ordinary observed prefix origin.
6. Define snapshot plus update reconstruction only if sequence completeness
   can be established.

Acceptance:

- Fixture tests cover announce, withdraw, RIB snapshot, multiple origin AS,
  IPv4, IPv6, malformed/truncated MRT or JSON, time ordering and beacon
  classification.
- Different collectors remain separate.
- “Not seen” is scoped to collector and interval.
- Historical and current observations are never merged without timestamps.

## Phase 5 — Correlation and evidence evaluation

Tasks:

1. Join evidence using family-aware inclusive interval intersection.
2. Emit exact, contains, contained-by, partial-overlap and no-overlap
   relationships.
3. Keep more-specific prefixes limited to their intersecting subranges.
4. Preserve multiple origins and conflicts.
5. Apply categorical evidence quality, freshness, agreement and confidence
   assessments independently.
6. Include source terms status and missing/error evidence in outputs.

Acceptance:

- Tests prove that a more-specific prefix is not assigned to a larger
  candidate interval.
- MOAS is preserved without arbitrary winner selection.
- Registration/BGP disagreement is surfaced, not silently resolved.
- Duplicate or related RIS, RouteViews, and RIPEstat observations do not count
  as independent corroboration without documented lineage and vantage.
- Stale, missing, failed, redacted and valid-empty sources have distinct
  statuses.
- No confidence percentages or physical-location claims.

## Phase 6 — Controlled evaluation and audit

Tasks:

1. Run all tests offline first.
2. After separate approval, run a small number of permitted, documented
   lookups against explicitly selected public resources; do not run a full
   DB-IP discovery or batch RDAP sweep.
3. Compare selected results with a second source only where distinct
   provenance/vantage is documented; otherwise report the comparison as
   related or independence-unknown, not independent corroboration.
4. Record machine, software version, source snapshot, query/retrieval times,
   terms, limitations, and discrepancies.
5. Review output wording with a research supervisor before publication.

Acceptance:

- Query scope and rate policy are approved.
- Outputs preserve provenance and uncertainty.
- A negative result is never overstated as global absence.
- No API/dashboard/SpiderFoot integration is included in this milestone.

## Test strategy

- Phase 1 tests use synthetic local fixtures and pure in-memory fakes only.
  No HTTP client, network transport, source-specific retrieval adapter,
  external data access, or Internet connection may be used.
- Pure unit tests for range overlap and route-prefix relations.
- Standard-library synthetic fixtures may cover domain models and local parsing
  contracts, but source-adapter contract tests belong in Phases 2, 3 and 4:
  delegated-report fixtures in Phase 2, RDAP/registry fixtures in Phase 3,
  and recorded licensed/permission-cleared BGP fixtures in Phase 4.
- Adapter contract tests may use only the transport or fixtures approved for
  their respective later phase; no live access is part of the implementation plan.
- Error-path tests for timeouts, throttling, missing fields, malformed payload,
  redirects and partial responses.
- Integration tests behind explicit opt-in and tiny fixtures only.
- Regression suite includes all Milestone 001 and 002 tests.
- No test may require Nmap, port scanning, live target probing, paid services,
  or a production dataset scan.

## Dependencies and operating environment

No dependencies are installed during this design phase. Prefer Python
standard library for models, IP interval logic and JSON handling. Choose an
MRT parsing package only after evaluating:

- Windows 10/Python 3.11 support;
- package and transitive dependency license;
- maintenance and security status;
- whether parsing can instead be isolated behind a subprocess or optional
  extra without altering the core service.

## Out of scope

- This documentation change authorizes no implementation.
- Live source integration and source-specific adapter implementation.
- HTTP clients or live API calls in Phase 1.
- External dataset downloads, live RDAP, live BGP, and source credentials.
- Phases 2, 3 and 4 until separate source permissions are satisfied.
- ASN/ISP implementation before design review approval.
- SpiderFoot or dashboard/API integration.
- Nmap or active network probing.
- Full DB-IP search or mass RDAP querying.
- Bulk registry/PeeringDB mirroring without explicit permission.
- Physical location validation or claims of complete IP coverage.

## Review gate

The documents in this directory require independent review. The current
design approval is conditional, not implementation authorization.
Implementation starts only after every selected source has a documented
permission status adequate for the exact use, the APNIC gate is resolved or
APNIC is excluded, the RIPE Terms/AUP controls are approved, and the project
owner separately approves source selection, access/terms, retention,
freshness policy, evidence-independence rules, and model semantics.
For a separately approved Phase 1, the project owner must limit that approval
to synthetic-fixture, offline-only development. Phase 1 approval must not be
used to authorize Phases 2, 3 or 4.
All required source operations must pass the operation-level gate and fail
closed. Preserve the existing Milestone 001 and 002 behavior and regression
suite; no implementation may regress those milestones.
No production readiness is asserted.
