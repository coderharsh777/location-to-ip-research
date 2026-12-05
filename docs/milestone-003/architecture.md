# Milestone 003 — Proposed Architecture

## Status and boundaries

This is a research/design proposal only. The service is independent of
SpiderFoot and does not change Milestone 002. It consumes retained
`CandidateAssociation` records from
`src\location_ip_research\models\discovery_result.py` and emits separate
evidence records plus a correlation view.

This documentation change authorizes no implementation. It is not a
production-readiness approval and does not enable source access.

Phase 1 may be approved separately as offline-only development using
synthetic fixtures and pure in-memory fakes. In that scope, no HTTP client,
network transport, live API call, source-specific retrieval adapter,
external dataset download or data access, live RDAP or BGP lookup,
or production/source credential may be introduced.

Phases 2, 3 and 4 remain blocked until their individual source permission
requirements are satisfied. A public endpoint or downloaded data is not
permission for query, processing, retention, derived analysis, or publication.

## Permission enforcement boundary

Every source operation must pass an operation-level permission check for
query, transient processing, persistent storage, derived analysis, and
publication or redistribution. Checks must fail closed: an absent,
ambiguous, expired, or incompletely evidenced permission disables the
adapter or operation.

An approval record must include decision owner, evidence, exact intended
operations, restrictions, review date, and applicable source terms. APNIC
remains excluded from geographic correlation until explicit written
clarification/permission is recorded.

The current package already uses `src\location_ip_research\models` and
`services`. Keep that convention and do not duplicate the existing
`ip_range_processor.validate_ip_range` helper. Do not copy or alter the
geographic matcher or distance service.

## Proposed package layout

The following layout is conceptual only. Creating these modules or adapters,
adding dependencies, or connecting the proposed components is not authorized
by this document.

Phase 1 is limited to offline evidence structures, range primitives, and
synthetic fixtures. It does not implement `evidence_evaluator.py`, confidence
scoring, source-independence scoring, or authoritative-source selection.

```text
src\location_ip_research\
  models\
    discovery_result.py                 # Existing; read-only input contract
    correlation_evidence.py             # Proposed normalized evidence types
    correlation_result.py               # Proposed result/candidate links
  services\
    discovery_engine.py                  # Existing; unchanged
    correlation_engine.py                # Orchestration over candidate ranges
    range_intersection.py                # Inclusive interval/prefix matching
    evidence_evaluator.py                # Status/freshness/agreement evaluation
    sources\
      base.py                             # Adapter protocol and common errors
      rdap_adapter.py                     # IANA bootstrap + RIR RDAP lookups
      delegated_stats_adapter.py          # NRO/RIR delegated report snapshots
      ripestat_adapter.py                 # Optional derived API
      ris_adapter.py                      # RIS Live/MRT adapter
      routeviews_adapter.py               # RouteViews MRT archive adapter
      peeringdb_adapter.py                # Optional, terms-gated context
      caida_adapter.py                    # Optional snapshot context
```

Only implement adapters selected after the terms/access gate in
[`source-permission-matrix.md`](./source-permission-matrix.md). A source
adapter is disabled unless the exact intended access, retention, and
publication scope has a documented permission decision. APNIC Whois-derived
registration use remains blocked for this geographic workflow until written
clarification/permission explicitly addresses RDAP applicability. Do not
silently replace APNIC evidence with another RIR's record. An adapter may be
omitted if its license, acceptable
use, Windows support, or format cannot be confirmed.

## Component responsibilities

### Input boundary

Accept an in-memory Milestone 002 `DiscoveryResult` or an iterable of its
`CandidateAssociation` records plus result metadata. Validate address
families/range boundaries using the existing standard-library parser helper.
Preserve the exact candidate range and reference.

If `candidates_truncated` is true, mark the overall correlation input as
partial. A per-candidate lookup may still proceed, but output must retain
`input_candidate_set_complete=false` and the source total/returned counts.
Never describe a batch over retained candidates as covering all geographic
matches in the search.

### Source adapters

Each adapter performs one source-specific task and returns raw response
metadata plus normalized evidence:

- RDAP adapter: obtains IANA bootstrap mappings, then queries the correct RIR
  network or autnum resource. For an approved IP lookup, the IP is a parameter
  sent to the approved registry endpoint; the project must never connect to,
  probe or scan the candidate IP address itself. It does not choose an RIR
  based on geography.
- Delegated-stats adapter: reads a dated NRO/RIR snapshot and emits allocation
  records; it never labels such records “routed.”
- BGP adapters: return observed route announcements with collector, prefix,
  origin set and event/RIB timestamp. They do not claim global visibility.
- RIPEstat adapter: return a derived API observation with its exact data call
  and upstream lineage where available; do not relabel it as a direct RIS or
  RouteViews observation.
- Directory adapters: return organization/network context with its own terms
  and freshness metadata.

Adapters must preserve raw status/error responses for 404/not-found, 429,
5xx, timeout, malformed response, referral, and partial result. Do not
silently convert failures into “no ASN” or “not routed.”

### Correlation engine

For each candidate range, query or match registration and BGP evidence
independently. Compare using inclusive integer interval intersections within
the same address family. Preserve every intersecting BGP prefix, all origin
ASNs, and source/collector/peer/timestamps. Do not collapse them to a single
organization or ASN. Apply
[bgp-prefix-intersection.md](./bgp-prefix-intersection.md) and
[bgp-evidence-independence.md](./bgp-evidence-independence.md): distinct
products are not independent evidence absent known lineage and vantage.

### Evidence evaluator

Derive categorical statuses such as `REGISTRATION_MATCHED`,
`BGP_ORIGIN_OBSERVED`, `MULTIPLE_ORIGIN_AS`, `NO_ROUTING_EVIDENCE`,
`STALE_ROUTING_EVIDENCE`, and `REGISTRATION_BGP_CONFLICT`. Preserve the
underlying records; statuses summarize evidence but do not replace it.

## Data flow

```text
Milestone 002 DiscoveryResult
  ├─ selected candidate ranges (preserve family and inclusive endpoints)
  ├─ search metadata (radius, result label, provenance, truncation counts)
  └─ input completeness flag
       ↓
range intersection service
       ↓
  ┌─────────────────┬──────────────────┬─────────────────┐
  │ RIR/RDAP lookup │ delegated snapshot│ BGP observations│
  └─────────────────┴──────────────────┴─────────────────┘
       ↓ separate, timestamped evidence records
correlation/evidence evaluator
       ↓
CorrelationResult with all evidence, matches, conflicts, freshness,
limitations, and completeness metadata
```

## Proposed adapter interface

Illustrative Python protocol (not implemented):

```python
class RegistrationSource(Protocol):
    def lookup_ip(self, address: IPv4Address | IPv6Address) -> SourceResponse: ...
    def lookup_asn(self, asn: int) -> SourceResponse: ...

class RoutingSource(Protocol):
    def routes_for_range(
        self, start: IPv4Address | IPv6Address, end: IPv4Address | IPv6Address,
        *, observed_since: datetime, observed_until: datetime,
    ) -> SourceResponse: ...
```

`SourceResponse` should include source identity, retrieval timestamp,
observation time/range, request reference, HTTP/source status, payload hash
when appropriate, terms/attribution identifier, and errors. Source-adapter
contract tests are later-phase work for the delegated statistics, RDAP and
BGP adapters. Test adapters must be deterministic local fixtures and must
never access an external site in Phase 1.

## Runtime and dependency strategy

- Keep core domain models and interval logic in the Python standard library
  (`ipaddress`, `datetime`, `json`, `typing`).
- No dependencies are installed during this phase.
- For RDAP/RIPEstat JSON, evaluate `urllib` or an already approved HTTP
  library only after implementation approval.
- MRT decoding may require a third-party parser. Select one only after
  Windows 10/Python 3.11 compatibility, project license, and data terms are
  reviewed and approved. Do not silently add `pybgpstream` or another package.
- Keep caching behind an explicit interface. Cache expiration, retained
  fields, response body storage, and purge behavior must comply with source
  terms. Never bulk mirror restricted databases by default.

## Security, privacy, and operations

- Passive retrieval only; do not probe target addresses or networks.
- Do not accept arbitrary user-supplied URLs in adapters; use allowlisted
  source origins and IANA bootstrap resolution.
- Set bounded connection/read timeouts, response-size limits, redirect
  limits, JSON validation, and request pacing.
- Do not log full RDAP entities unnecessarily; minimize personal/contact data.
- Record UTC timestamps and source errors. Handle `429` and `Retry-After`;
  use bounded retries with backoff and an operator-set rate ceiling.
- Keep credentials out of configuration unless a source is explicitly
  approved and credentials are non-paid; initial plan assumes none.
- User-facing or published results must preserve attribution and explicitly
  distinguish registry, routing, operator, and geographic claims.

  ## Design review gates

  The permission matrix and source-specific terms review are prerequisites to
  enabling any source. The current RIPE Database ordinary query allowance is
  subject to reasonable use; personal-data caps are separate and do not
  authorize bulk reuse. APNIC remains blocked pending explicit written
  clarification/permission. These documents do not authorize implementation;
  the project owner must approve the design and each source scope separately.

## Integration boundary

No Flask app, API, dashboard, or SpiderFoot hook is proposed here. Integration
is a Python service boundary only. Any later web or SpiderFoot integration
requires separate approval, compliance review, and explicit handling of
truncated Milestone 002 results.
