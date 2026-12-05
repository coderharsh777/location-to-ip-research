# Milestone 003 — References

**Accessed/reviewed:** 2026-12-05 where pages were retrievable. Links may
change; re-check the live terms before implementation. This list prefers
official source documentation and standards.

## RIPEstat and RIPE NCC

- [RIPEstat](https://stat.ripe.net/) — public data portal.
- [RIPEstat Data API documentation](https://stat.ripe.net/docs/data-api/ripestat-data-api) — official API documentation entry. During this review the documentation route was inconsistently rendered; do not infer a rate quota from the page title.
- [RIPEstat API example: AS overview](https://stat.ripe.net/data/as-overview/data.json?resource=AS3333) — illustrative public JSON route; endpoint data-call semantics vary.
- [RIPEstat API example: prefix overview](https://stat.ripe.net/data/prefix-overview/data.json?resource=193.0.0.0%2F21) — illustrative public JSON route.
- [RIPE Database terms](https://www.ripe.net/manage-ips-and-asns/db/support/documentation/terms/) — access, query and reuse restrictions.
- [RIPE Database Acceptable Use Policy](https://www.ripe.net/manage-ips-and-asns/db/support/documentation/ripe-database-acceptable-use-policy/) — reviewed 2026-12-05; ordinary query counts are unlimited subject to reasonable use; personal-data results are limited separately to 1,000 per 24 hours per IP or account, 20,000 per 24 hours per proxy IP, and three simultaneous connections. Enforce the AUP together with the Database Terms; these limits do not grant bulk extraction or reuse rights.
- [RIPE RIS overview](https://www.ripe.net/analyse/internet-measurements/routing-information-service-ris/) — collection purpose and RIS measurement beacon activity.
- [RIPE RIS MRT documentation](https://ris.ripe.net/docs/mrt/) — collector files, dump/update types and stated cadence (dumps every 8 hours, updates every 5 minutes at time reviewed).
- [RIPE RIS Live](https://ris-live.ripe.net/) — real-time JSON-over-WebSocket BGP feed.
- [RIPE NCC RDAP endpoint](https://rdap.db.ripe.net/) and [RDAP help](https://rdap.db.ripe.net/help).

## IANA and RDAP standards

- [IANA RDAP DNS/bootstrap registry](https://www.iana.org/assignments/rdap-dns/rdap-dns.xhtml).
- [IANA IPv4 bootstrap JSON](https://data.iana.org/rdap/ipv4.json).
- [IANA IPv6 bootstrap JSON](https://data.iana.org/rdap/ipv6.json).
- [IANA ASN bootstrap JSON](https://data.iana.org/rdap/asn.json).
- [RFC 9224 — Finding the Authoritative Registration Data Access Protocol (RDAP) Service](https://www.rfc-editor.org/rfc/rfc9224).
- [RFC 9082 — Registration Data Access Protocol (RDAP) Query Format](https://www.rfc-editor.org/rfc/rfc9082).
- [RFC 9083 — RDAP JSON Responses](https://www.rfc-editor.org/rfc/rfc9083).
- [RFC 6396 — Multi-Threaded Routing Toolkit (MRT) Routing Information Export Format](https://www.rfc-editor.org/rfc/rfc6396).
- [RFC 7249 — Internet Number Registry allocation/assignment reporting requirements](https://www.rfc-editor.org/rfc/rfc7249).

## RIR RDAP and terms

- [ARIN RDAP overview](https://www.arin.net/resources/registry/whois/rdap/).
- [ARIN RDAP service](https://rdap.arin.net/registry/).
- [ARIN Whois Service Terms of Use](https://www.arin.net/resources/registry/whois/tou/) — page states effective 9 April 2014; terms restrict specified uses and public republication.
- [ARIN statistics](https://www.arin.net/reference/research/statistics/) — aggregated monthly/yearly statistics; not a substitute for resource-specific RDAP.
- [APNIC RDAP service](https://rdap.apnic.net/).
- [APNIC Whois acceptable use/copyright](https://www.apnic.net/manage-ip/using-whois/bulk-access/copyright/) — includes restrictions on bulk reproduction and explicit prohibition on using the database to map IP addresses to geographic locations.
- [LACNIC RDAP service](https://rdap.lacnic.net/rdap/).
- [LACNIC RDAP information](https://www.lacnic.net/registration-data-access-protocol).
- [AFRINIC RDAP service](https://rdap.afrinic.net/rdap/).
- [AFRINIC RDAP help](https://rdap.afrinic.net/rdap/help).
- [AFRINIC Whois/RDAP terms](https://afrinic.net/whois-terms).

## RIR delegated statistics

- [NRO RIR Statistics](https://www.nro.net/about/rirs/statistics/) — states the extended delegated report is updated daily and covers IPv4 ranges, IPv6 ranges, and ASNs.
- [NRO delegated-statistics README](https://www.nro.net/wp-content/uploads/nro-extended-stats-readme5.txt) — format/interpretation reference linked from the NRO page; direct retrieval returned unavailable during this review, so re-check before writing a parser.
- [RIPE NCC delegated report mirror](https://ftp.ripe.net/pub/stats/ripencc/delegated-ripencc-latest).
- [APNIC delegated report mirror](https://ftp.ripe.net/pub/stats/apnic/delegated-apnic-latest).
- [LACNIC delegated report mirror](https://ftp.ripe.net/pub/stats/lacnic/delegated-lacnic-latest).
- [AFRINIC delegated report mirror](https://ftp.ripe.net/pub/stats/afrinic/delegated-afrinic-latest).
- [NRO/RIR organizations](https://www.nro.net/about/rirs/).

## BGP sources

- [RouteViews archive root](https://archive.routeviews.org/) — public archive root.
- [RouteViews BGP data directory](https://archive.routeviews.org/bgpdata/) — accessible directory listing observed; no reuse license or universal update schedule verified.
- [RouteViews project](https://www.routeviews.org/) — primary project homepage; page retrieval was unreliable during this review.
- [RIPE RIS MRT docs](https://ris.ripe.net/docs/mrt/).
- [RIS Live API documentation](https://ris-live.ripe.net/).

## Organization and network context

- [PeeringDB documentation](https://docs.peeringdb.com/).
- [PeeringDB public API documentation](https://www.peeringdb.com/apidocs/).
- [PeeringDB Acceptable Use Policy](https://www.peeringdb.com/aup) — bulk reproduction/transfer restrictions and use conditions.
- [CAIDA AS Rank](https://asrank.caida.org/) — customer-cone topology rankings; page states ranks are not based on traffic, revenue, users, or other non-topological measure.
- [CAIDA dataset catalog: AS organizations](https://www.caida.org/catalog/datasets/as-organizations/).
- [CAIDA public data directory](https://publicdata.caida.org/datasets/).
- [CAIDA AS relationships](https://publicdata.caida.org/datasets/as-relationships/).
- [CAIDA routing datasets](https://publicdata.caida.org/datasets/routing/).
- [BGP.tools](https://bgp.tools/) — public site; API terms and reuse conditions could not be verified in this review.

## Research caveats

- Examples that show a working endpoint do not establish its rate limit,
  permission to retain results, or a right to redistribute them.
- Public reachability is not a license. Review source-specific terms and
  artifact README files before use.
- Use official source timestamps and dataset snapshots, not the current
  workstation date, to describe evidence freshness.
- This project is research/design only; no external API polling, production
  range search, scan, or live correlation was performed as part of this phase.
- The source-specific permission states and unresolved terms are recorded in
  [source-permission-matrix.md](./source-permission-matrix.md). Public access
  is not treated as legal permission.
- The BGP prefix/range rules and source-independence requirements are
  documented in [bgp-prefix-intersection.md](./bgp-prefix-intersection.md)
  and [bgp-evidence-independence.md](./bgp-evidence-independence.md).
