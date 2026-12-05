# Milestone 003 — ASN and ISP Correlation Research

**Project:** Location-to-IP Research System  
**Phase:** Research and design only  
**Research snapshot:** 2026-12-05  
**Implementation:** Not authorized by this document

## Executive summary

Milestone 003 should enrich a Milestone 002 `CANDIDATE_GEOGRAPHIC_ASSOCIATION`
with separate registration, ASN, routing, and operator evidence. It must not
merge those claims into one “ISP” field. A registration record identifies a
registered resource or organization; a BGP observation records what a
particular collector saw at a time; a network directory describes an
organization's stated network/interconnection information. None proves who
serves a particular physical endpoint.

Recommended source hierarchy:

1. **RIR RDAP selected through IANA bootstrap** for authoritative, current
   registry objects, subject to each RIR's terms and query policies.
2. **NRO extended delegated statistics** for a dated, broad inventory of
   IPv4, IPv6, and ASN delegations, not current use or routing.
3. **RIPE RIS and RouteViews** as collector-scoped BGP evidence. They may
   provide different vantages, but must not be counted as independent
   confirmations solely because the products differ. Preserve collector,
   peer, prefix, origin set, event time and retrieval time.
4. **RIPEstat** as a derived API view, never interchangeable with a direct
   collector record. Preserve its upstream lineage; if lineage overlaps or is
   unknown, do not count it as an independent confirmation.
5. **PeeringDB** only as optional, community-maintained operator and
   interconnection context after reviewing its AUP and obtaining required
   permission for bulk replication/reuse.
6. **CAIDA AS Rank/AS-to-organization resources** for topology and organization
   grouping only, after reviewing the individual dataset terms and snapshot.
7. **BGP.tools** is not recommended as a core dependency until public API,
   rate-limit, freshness, and reuse terms are documented and verified.

No reviewed public source provides a universal guarantee of a free, unlimited,
redistributable dataset covering all registration and BGP evidence. “Publicly
reachable” is not equivalent to unrestricted reuse.

No source is approved for implementation by this research summary. The
[source permission matrix](./source-permission-matrix.md) is the authoritative
design-stage gate. APNIC remains blocked until written clarification/permission
explicitly covers this geographic-correlation use.

## Verified facts, uncertainties, and recommendations

### Verified from primary sources reviewed

- IANA publishes separate RDAP bootstrap documents for IPv4, IPv6, and ASN
  service discovery. The bootstrap process is standardized by RFC 9224.
- NRO describes its extended delegated report as daily updated and covering
  IPv4 ranges, IPv6 ranges, and ASNs.
- RIPE RIS documents MRT dumps every eight hours and updates every five
  minutes. RIS Live documents a real-time JSON-over-WebSocket feed.
- RIPE says RIS collects BGP data and also periodically announces and
  withdraws measurement “beacons.” A consumer should distinguish those
  project-originated events from ordinary observed announcements.
- ARIN Whois/RDAP terms permit specified Internet operational/technical
  research uses, prohibit specified commercial/marketing uses, and restrict
  republishing or making database data publicly available absent authorization.
- APNIC's Whois Database acceptable-use page expressly prohibits using that
  database to map an IP address to a geographic location. Because this
  project's workflow joins candidate ranges to geographic associations, do
  not use APNIC Whois-derived data for that workflow without APNIC's written
  determination/permission. Applicability of the Whois-specific wording to a
  particular RDAP access path must be confirmed before use; treat it as a
  blocking terms question, not as permission by default.
- The current RIPE Database AUP lists ordinary query counts as unlimited
  subject to reasonable use, with separate personal-data result limits:
  1,000 per 24 hours per client IP or Access Account, 20,000 per 24 hours per
  proxy IP, and no more than three simultaneous connections. The Terms and
  AUP both apply; these query limits do not grant bulk extraction, retention,
  or reuse permission.
- PeeringDB AUP restricts reproduction and bulk transfer; its terms describe
  Internet operational purposes and Internet research/analysis but require
  permission for bulk reproduction/transfer.
- CAIDA AS Rank describes rankings based on customer-cone topology and
  explicitly says this is not a ranking by traffic, revenue, users, or other
  non-topological measure.
- The current project has a `src\location_ip_research\services` and
  `models` layout. Its `CandidateAssociation` preserves the original
  inclusive range, family, source dataset release, distance, radius,
  `CANDIDATE_GEOGRAPHIC_ASSOCIATION`, provenance, and limitations. The
  correlation service can consume that model without changing Milestone 002.

### Not verified or not uniformly documented

- A public, current numeric rate limit for RIPEstat, each RIR RDAP service,
  RIPE RIS Live, RouteViews archives, PeeringDB API, BGP.tools, or CAIDA was
  not established by the sources reviewed. Do not invent a quota. Follow
  service-specific AUPs, `Retry-After`, documented HTTP headers, and
  conservative configurable client pacing; obtain written guidance where
  required.
- A blanket redistribution license for RIPE RIS or RouteViews archive data
  was not located in the reviewed pages. Public archive access does not settle
  reuse rights. Re-check specific data-product terms before storing,
  redistributing, or publishing derived results.
- RIR RDAP metadata and freshness vary by registry and object. Public access
  does not create a universal license for bulk copying or republishing.
- BGP.tools' public documentation/terms were not retrievable in a form that
  settled API availability, limits, update interval, or license.
- CAIDA terms, access and update schedules are dataset-specific; review each
  README/catalog record for any dataset actually selected.

### Engineering assumptions and recommendations

- Use standards-based IANA bootstrap to select the responsible RDAP service;
  never hard-code a single RIR as the universal IP registry.
- Treat RDAP registration, RIR delegation statistics, ASN organization
  records, BGP observations, and operator directories as independent evidence
  objects with separate timestamps and source references.
- Use a small number of permitted, one-resource-at-a-time RDAP queries for
  the initial prototype. Do not bulk-download RIR databases or cache more
  than the governing terms permit.
- Prefer ordinary passive BGP observations from collector feeds/archives.
  Preserve collector identity and vantage; classify RIS beacons separately.
- Start with RIPEstat for a small research adapter only if its source terms
  and per-module semantics are confirmed at implementation time. Independently
  verify important conclusions with direct RDAP and a second BGP collector
  where available.
- Do not infer retail ISP identity from an RIR registrant, ASN name, ASN
  holder, or PeeringDB network name alone.
- Do not infer independent corroboration from distinct BGP products. Apply
  the provenance and deduplication rules in
  [bgp-evidence-independence.md](./bgp-evidence-independence.md).
- Preserve every intersecting route prefix, origin ASN set, and exact
  interval; see [bgp-prefix-intersection.md](./bgp-prefix-intersection.md).

## Source categories

### Registration and delegation

RDAP is the preferred per-resource lookup protocol; IANA bootstrap indicates
which service is authoritative for an IP resource or ASN. RIR delegated
statistics are useful for inventory and allocation-status context but do not
show that a range is currently routed or used by the original recipient.

### Routing

RIPE RIS and RouteViews observe BGP from their own collectors and peers.
Different collectors see different paths and announcements. BGP origin
observations must therefore carry collector, observation time, route prefix,
and all origin ASNs; one collector's absence of an announcement is not proof
that a prefix is globally unrouted.

### Organization and operator context

RDAP entities and ASN objects give registered identity/description. PeeringDB
and CAIDA can add network or topology context but have distinct data
governance and semantics. Record them as source claims; do not convert them
into an unqualified “ISP” identity.

## Research integrity

For every field or derived conclusion, preserve:

- source and source record/reference;
- retrieval timestamp in UTC;
- source observation/registration timestamp, if supplied;
- source/service response status and verification status;
- data freshness assessment and policy used for that assessment;
- applicable terms, license and attribution status;
- limitations and any conflicting evidence.

Never describe a registered organization, an ASN, an observed BGP route, or a
geographic database coordinate as proof of physical device location.

## References

See [references.md](./references.md) for primary documentation links and
source-specific verification notes. See
[source-comparison.md](./source-comparison.md) for the detailed comparison,
[source-permission-matrix.md](./source-permission-matrix.md) for use gates,
and [design-remediation-report.md](./design-remediation-report.md) for the
conditions clarified in this update.
