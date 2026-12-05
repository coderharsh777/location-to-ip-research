# Milestone 003 — Correlation Methodology

## Purpose and non-claims

Correlate a Milestone 002 candidate IP interval with separately sourced
registration, allocation, ASN, BGP, and operator-context evidence. The output
is a set of scoped evidence relationships, not a single “owner” or “ISP”
answer.

Nothing in this method proves physical endpoint location, subscriber
identity, or that a route was used by a particular device. Geographic
association stays an independent input and must retain the label
`CANDIDATE_GEOGRAPHIC_ASSOCIATION`.

## Candidate intake

1. Preserve search ID, original source dataset/release, original textual
   inclusive endpoints, family, coordinates/distance, result label, path and
   checksum metadata, and evidence limitations.
2. Record whether the Milestone 002 input was truncated. If the parent
   `DiscoveryResult.candidates_truncated` is true, set
   `input_candidate_set_complete=false`, carry total/returned counts, and add
   `INPUT_CANDIDATE_SET_TRUNCATED`.
3. Perform per-candidate analysis if requested, but never report the batch as
   covering every geographic candidate in the original search.
4. Parse candidate boundaries with the existing `ip_range_processor`
   contract; reject mixed families, reversed endpoints and malformed
   addresses. Keep IPv4 and IPv6 in separate comparison domains.

## Inclusive interval comparison

Represent each valid range as integers `[start, end]`, inclusive, with family
width tracked separately. A CIDR prefix `P` maps to:

```text
prefix_start = int(P.network_address)
prefix_end   = int(P.broadcast_address)
```

Two ranges overlap if and only if:

```text
same_family
and candidate_start <= evidence_end
and evidence_start <= candidate_end
```

The intersection is:

```text
[max(candidate_start, evidence_start),
 min(candidate_end, evidence_end)]
```

Do not enumerate IP addresses. Preserve original endpoint strings alongside
normalized values. A future index may use interval trees or a database range
index, but it must preserve these inclusive semantics.

## Relation classifications

For each allocation or route interval, classify its relation to the candidate
range:

- `EXACT`: both inclusive boundaries equal.
- `EVIDENCE_CONTAINS_CANDIDATE`: evidence interval contains the entire
  candidate interval.
- `CANDIDATE_CONTAINS_EVIDENCE`: candidate contains the evidence interval.
- `PARTIAL_OVERLAP`: non-empty intersection, with neither containing the
  other.
- `NO_OVERLAP`: disjoint intervals or different families.

For BGP prefixes, add `MORE_SPECIFIC` and `LESS_SPECIFIC` labels only when
defined relative to the candidate's CIDR representation. An arbitrary DB-IP
range is not necessarily a CIDR prefix; do not pretend it has one prefix
length. The interval relation is authoritative for range intersection.

## Registration/allocation correlation

### RDAP

- Use IANA RDAP bootstrap (IPv4, IPv6, ASN) to identify the registry service.
- Query network objects for IP resources and autnum objects for ASNs.
- Preserve the returned network boundaries, status, handles/entities, events,
  source URL/object reference, retrieval time, and any source `last changed`
  or registration event time.
- Follow referrals only as allowed by RDAP/registry behavior; record redirect
  chain and final authoritative service.
- A returned registration object is evidence for that resource object. It
  does not establish current routing, actual operator, or actual end user.
- If an input range overlaps multiple RDAP objects, retain each object and
  its interval intersection. Do not force one registered organization over
  the entire range.
- Not-found, redacted, rate-limited and server-error responses are distinct
  states. Do not translate them into “unallocated.”
- Use low-volume individual queries only after confirming each registry's
  terms. APNIC data use is blocked for geographic mapping until written
  clarification/permission is obtained.

### Delegated reports

- Parse a dated NRO/RIR snapshot into allocation records with registry,
  country-as-reported, type, start, size, date, and status.
- Convert IPv4 count or IPv6 prefix length according to the report's
  documented format and version; validate resource bounds without expansion.
- Preserve snapshot date, filename, and row reference.
- Compare report intervals with the candidate using the same inclusive
  relation operation.
- A delegated statistics row is not a routed prefix, a current-use assertion,
  an ISP record, or evidence that users remain in the allocation country.

## BGP correlation

### What a route observation means

A BGP observation is “collector X recorded prefix P with origin set A at
time T.” It is not a statement that all networks saw that route, that traffic
used it, or that the allocation is registered to the origin ASN.

Store the source, collector, peer if supplied, prefix, origin ASN set,
observation type (RIB, announcement, withdrawal, or derived API result),
event/snapshot time, retrieval time, and whether an event is a measurement
beacon. Do not discard multiple origin ASNs.

### Longest-prefix match and range coverage

Longest-prefix-match is applied per destination address. A more-specific
route can override a less-specific route for addresses within only part of a
candidate range. Therefore:

- A route that contains the candidate does not prove that the same origin
  serves all addresses if more-specific routes exist.
- A more-specific route intersecting one part of a candidate must not be
  attributed to the whole candidate.
- Multiple disjoint more-specific routes may cover different parts and have
  different origins.
- Overlapping simultaneous announcements at the same prefix can have
  multiple origins (MOAS) and must be represented as a set, not resolved by
  arbitrary choice.
- A more-specific advertisement does not necessarily mean every router
  accepts it or forwards traffic the same way; route collector vantage and
  policy matter.

For each collector and time snapshot, preserve all intersecting prefixes and
their interval intersections. If computing a per-address effective
longest-prefix view, derive it only from a complete, time-aligned RIB and its
subsequent updates for that collector, with withdrawals applied. Record the
reconstruction window and completeness. Do not infer a single origin for an
entire arbitrary interval from one matching prefix.

The complete relation vocabulary, IPv4/IPv6 examples, and conflict semantics
are specified in [bgp-prefix-intersection.md](./bgp-prefix-intersection.md).
Preserve each prefix, intersection, origin set, source, and observation time
as separate evidence.

### Multiple origins and changes

- Keep all origin ASNs observed for a prefix at the same source/time window.
- Mark `MULTIPLE_ORIGIN_AS` if a single observed prefix has multiple origin
  ASNs in the same relevant view; preserve source representation and
  ambiguity.
- Treat announcements and withdrawals as timestamped events. Do not merge
  different dates into a timeless “current” status.
- A current RIB snapshot is a snapshot, not an event history. An update file
  is an event stream, not necessarily a complete state without an initial
  RIB and uninterrupted updates.
- Keep each collector's state separate. Agreement across collectors is
  scoped corroboration only when observations are time-aligned and provenance
  supports a distinct vantage; it is not proof of global propagation.
- RIPEstat is a derived API observation. It must not be counted as an
  independent confirmation of RIS or RouteViews when upstream lineage
  overlaps or is unknown.
- Deduplicate only exact semantic duplicates with sufficient provenance.
  Distinct product names do not prove source independence. Apply
  [bgp-evidence-independence.md](./bgp-evidence-independence.md).
- RIPE RIS measurement beacons must be tagged and excluded from ordinary
  candidate-origin claims unless the analysis explicitly studies those
  beacons.

## Registration-versus-routing comparison

Compare evidence only after aligning:

1. address family;
2. overlapping interval/prefix;
3. relevant time windows;
4. object/ASN semantics; and
5. sources and verification status.

Possible results:

- `REGISTRATION_MATCHED`: a source registration object overlaps the candidate
  and was parsed successfully.
- `BGP_ORIGIN_OBSERVED`: at least one scoped collector observation covers an
  interval in the candidate.
- `REGISTRATION_BGP_CONFLICT`: a source-backed relationship appears
  inconsistent (for example, registered origin/organization linkage differs
  from observed route origin). Store the exact records and explain that RIR
  registration and BGP origin describe different roles and may legitimately
  differ due to leasing, downstream origination, transfers or operational
  arrangements.
- `SOURCE_CONFLICT`: two source records disagree about the same semantic
  field/resource/time. Do not collapse to a preferred value without an
  explicit adjudication rule.
- `NO_ROUTING_EVIDENCE`: no route matched within the query window/source
  scope. This does not mean globally unrouted.
- `NOT_OBSERVED_IN_SCOPE`: no record was returned for a declared
  source/collector/time/query scope. This does not establish that the route
  does not exist.
- `INSUFFICIENT_EVIDENCE`: the source response, coverage, or time alignment
  cannot support a conclusion.

## Time, freshness, and snapshots

- Capture retrieval time in UTC for every request/file.
- Preserve source observation timestamps exactly and normalize to UTC without
  losing the original source representation/time zone.
- Derive freshness from source observation or publication time, not retrieval
  time alone.
- Define per-source aging/staleness windows only after reviewing source
  cadence and operational requirements. Do not choose a generic BGP or RDAP
  age threshold without rationale.
- If timestamps are absent or incomparable, freshness is `UNKNOWN`, not
  `FRESH`.
- Historical registrations and historical routes remain historical evidence
  and are never silently treated as current.

## Failure handling

Represent transport failure, HTTP error, rate limit, malformed payload,
bootstrap miss, no matching object, redaction, and valid empty result
separately. Persist enough metadata to distinguish “not found” from “not
queried” and “query failed.” Retries must respect source terms and bounded
backoff.

## Source permission gate

Before any adapter is enabled, resolve its exact access, retention, and
publication scope in
[source-permission-matrix.md](./source-permission-matrix.md). APNIC is
blocked for geographic correlation until written clarification/permission
explicitly covers RDAP and this use. Do not substitute another RIR silently.
RIPE Database use must satisfy both current Terms and AUP; unlimited ordinary
query counts remain subject to reasonable use and do not permit unlimited
extraction or reuse.
