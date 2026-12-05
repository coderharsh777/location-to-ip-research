# Milestone 003 — Design Remediation Report

**Status:** Documentation remediation complete; implementation is not
authorized.
**Review date:** 2026-12-05.

## Changes delivered

- Corrected the implementation plan to state that this documentation change
  authorizes no implementation.
- Clarified that Phase 1 may receive separate approval only for offline-only
  development with synthetic local fixtures and pure in-memory fakes, with no
  HTTP client, network transport, source-specific retrieval, external data
  access, live RDAP/BGP, or production source credentials.
- Explicitly kept Phases 2, 3 and 4 blocked until their individual source
  permission requirements are satisfied.
- Added fail-closed, operation-level permission requirements for query,
  transient processing, persistent storage, derived analysis, and
  publication/redistribution, including required approval-record fields.
- Updated the architecture to repeat the offline Phase 1 boundary and
  operation-level gate.
- Added
  [`phase1-implementation-readiness-report.md`](./phase1-implementation-readiness-report.md),
  covering the corrected strict-CIDR, relation, timestamp, evidence-separation,
  synthetic-fixture, and offline-only Phase 1 plan.
- Updated source conditions and RIPE AUP details in
  [`source-comparison.md`](./source-comparison.md).
- Added the source-by-source
  [`source-permission-matrix.md`](./source-permission-matrix.md).
- Added the
  [`bgp-prefix-intersection.md`](./bgp-prefix-intersection.md) specification,
  with IPv4/IPv6 examples, inclusive intersections, MOAS, and conflict rules.
- Added
  [`bgp-evidence-independence.md`](./bgp-evidence-independence.md) covering
  RIPE RIS, RouteViews, RIPEstat, provenance, source dependence, and
  deduplication.
- Updated the other Milestone 003 design documents and gated
  [`implementation-plan.md`](./implementation-plan.md).

## Decisions clarified

- APNIC Whois-derived registration data is blocked for geographic correlation
  unless written clarification/permission explicitly covers the workflow.
  RDAP is not presumed exempt; no other RIR is silently substituted.
- No source is recorded as approved merely because its endpoint is public.
  The matrix records scope, terms, restrictions, status, references, review
  date, and unresolved questions.
- RIPE's current AUP distinguishes unlimited ordinary query counts subject
  to reasonable use from personal-data result limits. The published limits
  include 1,000 personal-data results per 24 hours per IP/account, 20,000 per
  24 hours for a proxy IP, and three simultaneous connections. The Terms and
  Conditions and AUP both apply; these query limits do not grant bulk
  extraction, retention, or reuse rights.
- A candidate range can intersect multiple BGP prefixes. Every prefix,
  intersection, origin set, source, collector, peer, and observation time
  stays distinct. Neither a prefix intersection nor an origin ASN proves
  ownership or service across the full candidate range.
- RIS, RouteViews, and RIPEstat product differences are not enough to claim
  independent confirmation. Evidence lineage and vantage are required;
  undisclosed lineage remains unknown.
- Confidence cannot increase through duplicate evidence. Registration,
  allocation, routing, operator context, and geographic association remain
  separate claim categories. Missing evidence is not evidence of absence.

## Outstanding permission questions

- APNIC: obtain written clarification/permission covering RDAP, geographic
  association, correlation, storage, and publication; until then the source
  remains blocked.
- RIPE: establish that the exact query and retention/publication behavior
  complies with both Terms and AUP; enforce reasonable use, personal-data
  limits, and connection limits.
- ARIN, LACNIC, and AFRINIC: confirm applicable RDAP terms, use, retention,
  and publication for the proposed workflow.
- RIS, RouteViews, RIPEstat, NRO/RIR reports, PeeringDB, and CAIDA: confirm
  exact artifact/API terms, upstream lineage, retention, attribution, and
  derived-result publication rights.
- BGP.tools: verify provider identity, API, lineage, limits, freshness, and
  reuse terms before considering inclusion.

## Validation

- Phase 1 is documented as strictly offline with synthetic fixtures.
- No live source integration or live retrieval is authorized.
- No source or operation is treated as approved merely from public availability.
- APNIC remains excluded from geographic correlation pending explicit written
  clarification/permission.
- BGP evidence independence and exact prefix-intersection rules remain
  preserved.
- Milestone 001 and 002 behavior and the existing regression suites remain
  unchanged; this remediation did not execute or independently verify them.
  No passing regression result is claimed by this report.
- All nine existing Milestone 003 documents plus four remediation documents
  are required and present in this directory.
- Internal document links use sibling filenames and are intended to resolve
  within `docs/milestone-003/`.
- Every source in the permission matrix has one of the required permission
  states. APNIC is `BLOCKED`.
- All implementation language is conditional on a separate owner approval
  and source-terms gate; no production readiness is asserted.
- This was documentation-only work. No application source code, tests,
  dependencies, dataset, API, dashboard, or SpiderFoot file was changed.
