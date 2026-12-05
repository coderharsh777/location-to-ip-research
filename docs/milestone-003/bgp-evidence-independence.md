# Milestone 003 — BGP Evidence Independence and Deduplication

**Status:** Design only; no BGP source adapters or retrieval authorized.

## Required provenance

Every retained route observation must preserve, when available:

- source and product (`RIPE RIS`, `RouteViews`, or `RIPEstat` data call);
- upstream source/collector lineage, not just the API or file provider;
- collector and collector identifier;
- peer identifier and peer ASN;
- prefix and address family;
- complete origin ASN set and source representation;
- event type (RIB entry, announcement, withdrawal, or derived API result);
- source event/observation timestamp and timestamp precision;
- local retrieval timestamp;
- artifact, URL, data-call parameters, snapshot identity, and record reference;
- parse/verification status, freshness, known source limitations, and terms
  status.

Missing metadata remains unknown. Retrieval time must never substitute for
event time.

## Independence model

Track two different concepts:

1. **Product identity** — which interface/file delivered the record.
2. **Evidence lineage and vantage** — which upstream collector, peer, feed,
   or source observations support it.

Different product names do not establish independent evidence. Classify
lineage as `SAME_KNOWN_UPSTREAM`, `OVERLAPPING_OR_RELATED`,
`DISTINCT_KNOWN_VANTAGE`, or `UNKNOWN`. Only treat records as independent
corroboration when a documented source/vantage basis supports it; otherwise
keep them in the same evidence group or mark independence unknown.

### RIPE RIS

- A RIPE RIS MRT/RIS Live record is direct collector evidence only when the
  retained record is traceable to the identified RIS collector and event or
  RIB record.
- Different RIS collectors are separate vantage records, not automatically
  statistically or operationally independent observations. Preserve each
  collector and peer.
- RIS measurement beacons are project-originated measurement events and must
  be tagged separately from ordinary observed announcements.

### RouteViews

- Preserve the RouteViews collector, peer, file, and record/time reference.
- RouteViews is a different collection product from RIS, but may observe
  overlapping peers, paths, or common upstream routing information. Do not
  treat it as independent solely because the project/provider differs.
- A comparison across RIS and RouteViews is a cross-vantage corroboration
  only when records are time-aligned and their relevant collector/peer
  provenance is known; residual shared-source dependence remains possible.

### RIPEstat

- Treat a RIPEstat result as a derived API observation, not direct collector
  evidence.
- Preserve the exact data-call name, query arguments, response metadata,
  query/build time, and any documented upstream source/collector identity.
- If RIPEstat's underlying collector or upstream lineage is the same as a
  RIS or RouteViews record, group them as related evidence. If lineage is
  undisclosed, mark `UNKNOWN`; do not count RIPEstat plus a direct collector
  result as two independent confirmations.
- RIPEstat may aggregate, normalize, or summarize observations. Retain the
  API's semantics and do not invent underlying peer/event detail absent from
  the response.

## Deduplication rules

1. Preserve raw source observations as immutable evidence records. Dedup
   derived display rows without deleting provenance.
2. A candidate duplicate key for a raw event includes source lineage,
   collector, peer (when available), prefix, full origin set, event type,
   event timestamp/precision, and source record identifier. Do not use
   prefix-plus-ASN alone.
3. Normalize timestamps only for comparison; preserve source timestamp text
   and precision. Do not collapse distinct events whose timestamps are
   rounded or missing.
4. Deduplicate only exact semantic duplicates with sufficient matching
   provenance. When linkage is uncertain, retain both records and mark
   `POSSIBLE_DUPLICATE` or `LINEAGE_UNKNOWN`.
5. A repeated RIB row, a later announcement, and a RIPEstat summary are not
   interchangeable evidence even if their prefix and origin sets match.
6. Cross-source disagreement is retained as a conflict with source/time
   references. A missing observation from one source is not a negative route
   assertion and does not disprove another source's observation.
7. Count independent evidence groups, not product rows. Duplicate or
   related-source records must not increase confidence.

## Absence semantics

Represent absence only with explicit query scope: source, collector(s),
peer(s) if applicable, prefix/range, time interval, and completeness. Use
`NOT_OBSERVED_IN_SCOPE` rather than `NO_ROUTE_EXISTS`. If source coverage or
lineage is unknown, the result is `UNKNOWN` or `INCOMPLETE`, not evidence of
absence.
