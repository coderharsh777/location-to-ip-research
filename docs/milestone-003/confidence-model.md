# Milestone 003 — Evidence Quality and Confidence Model

## Principles

- Do not emit arbitrary numeric confidence percentages.
- Do not calculate one score that merges registry, BGP, operator and
  geographic evidence.
- A strong ASN or routing conclusion is not strong geographic evidence.
- Keep evidence quality, evidence agreement, correlation confidence and
  geographic accuracy as separate dimensions.
- Every derived status must be traceable to evidence IDs, source, times,
  comparison interval, and explicit rules.
- Duplicate or related-source observations never count as separate
  corroboration. Apply the source-lineage and deduplication rules in
  [bgp-evidence-independence.md](./bgp-evidence-independence.md).

## Separate assessment dimensions

### 1. Evidence quality

Assess each evidence item individually:

| Dimension | Suggested categories | What is assessed |
|---|---|---|
| Authority | `AUTHORITATIVE_FOR_RECORD_TYPE`, `REPUTABLE_SECONDARY`, `COMMUNITY_MAINTAINED`, `UNKNOWN` | Whether the source is authoritative for this specific claim, not globally |
| Integrity | `RESPONSE_RECEIVED`, `PARSE_VALIDATED`, `REFERENCE_RESOLVED`, `CORROBORATED`, `UNVERIFIED`, `ERROR` | Retrieval and structural checks; none automatically proves truth |
| Freshness | `FRESH`, `AGING`, `STALE`, `UNKNOWN` | Relative to source-specific, documented freshness policy |
| Specificity | `EXACT`, `CONTAINING`, `MORE_SPECIFIC`, `PARTIAL_OVERLAP`, `NO_MATCH` | Spatial range relation and prefix granularity |
| Completeness | `COMPLETE_FOR_QUERY_SCOPE`, `PARTIAL`, `UNKNOWN` | Whether response/collector/time window covers the stated query |
| Terms | `CLEARED`, `APPROVAL_REQUIRED`, `UNRESOLVED`, `PROHIBITED` | Permission to query, retain, derive and distribute |

These are labels, not probabilities. An evidence record can be authoritative
for registration but weak for current routing.

### 2. Evidence agreement

Represent agreement for each pair of comparable claims:

- `AGREE`: same semantics, overlapping resource, comparable timeframe.
- `PARTIAL_AGREEMENT`: evidence agrees only for some subranges or intervals.
- `CONFLICT`: mutually inconsistent claims for same semantics, resource
  intersection and comparable time.
- `NOT_COMPARABLE`: different roles or non-overlapping intervals/times.
- `INSUFFICIENT`: response/coverage cannot determine agreement.

Do not call registration and observed BGP origins contradictory merely
because the named organizations differ. First establish which role each
source field represents.

### 3. Correlation confidence

Use a categorical, explainable determination per relationship, such as:

- `SUPPORTED`: direct, specific evidence with source/timestamp and no
  unresolved material conflict in the stated scope.
- `TENTATIVE`: partial, indirect, stale, single-vantage or conflicting
  evidence exists.
- `UNSUPPORTED`: the required evidence is absent or not comparable.
- `NOT_ASSESSED`: no rule or compliant source was available.

This is not a probability. Each label must list the supporting evidence IDs,
scope, rule, and caveats. Source independence matters: two derived services
that consume the same collector feed are not necessarily independent
corroboration.

Count distinct, documented evidence groups rather than response rows.
RIPEstat and a direct RIS/RouteViews record with shared or unknown upstream
lineage are not independent confirmations. A separate collector or product
is not automatically independent; record lineage and peer/vantage evidence.

### 4. Geographic accuracy

Keep the Milestone 002 geographic association as an independent,
approximate dataset claim. For Milestone 003, use `NOT_VERIFIED` unless
independent ground-truth evidence exists and has been separately designed
and approved. RIR allocation, ASN organization, BGP origin, PeeringDB record,
and CAIDA topology do not increase confidence in physical location.

Explicitly prohibited inferences:

- A registry organization is not proof of the actual ISP serving an endpoint.
- ASN registration is not proof of physical presence or endpoint location.
- BGP origin is not proof of subscriber service or that an origin serves the
  whole candidate interval; preserve prefix-level intersections.
- A DB-IP coordinate association is not verified device location.
- Missing, redacted, failed, or unobserved evidence is not evidence of
  absence. Keep these conditions distinct from a valid scoped negative result.

## Freshness policy proposal

At implementation time, define per-source categories based on actual source
cadence and the project's question:

- RIPE RIS/RouteViews: compare `observed_at` with query time and note whether
  it is a live event, current RIB, or historical snapshot.
- RIPEstat: preserve API query interval and build/source timestamp when
  supplied; endpoint-specific semantics govern.
- RDAP: use object event/last-changed fields when present; retrieval time is
  not the object-change time.
- NRO delegated report: use report snapshot date; daily publication is a
  cadence, not proof that each record changed that day.
- PeeringDB/CAIDA: use record/snapshot date if available; otherwise
  `UNKNOWN`.

Avoid one hard-coded “stale after N days” value for every source. If an
operational threshold is later needed, document its rationale and make it
configurable by evidence type/source.

## Conflict handling

1. Retain all source records unchanged or with a documented normalization.
2. Detect conflicts only for the same field semantics and overlapping
   resource/time scope.
3. Emit the specific conflict and both references; do not pick a winner
   silently.
4. Distinguish stale evidence from current conflicting evidence.
5. Keep missing evidence separate from negative evidence.
6. Require human review for unresolved conflicts that materially change an
   attribution or are intended for publication.

## Reporting language

Allowed example:

> “The registry response associates the overlapping allocation object with
> organization X. Collector A observed prefix P with origin ASN N at time T;
> collector B did not report that prefix in the retrieved snapshot. These
> claims have different scope and are not evidence of physical endpoint
> location.”

Avoid:

- “ASN N owns the devices here.”
- “ISP X serves this location.”
- “The IP is physically inside the radius.”
- “100% confidence.”
