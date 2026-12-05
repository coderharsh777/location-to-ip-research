# Milestone 003 — Source Comparison

**Review date:** 2026-12-05. “Not documented/verified” means no reliable
primary-source statement was found during this review; it is not evidence
that a limit or condition does not exist. Reconfirm terms immediately before
implementation.

Source permission decisions and unresolved terms are tracked in
[source-permission-matrix.md](./source-permission-matrix.md). No source is
approved solely because its endpoint is publicly reachable. BGP
intersection and source-independence rules are specified in
[bgp-prefix-intersection.md](./bgp-prefix-intersection.md) and
[bgp-evidence-independence.md](./bgp-evidence-independence.md).

## Comparison

| Source / provider | Organization | Data type | IPv4 | IPv6 | API / download | Free access conditions | Rate limits | Update frequency / freshness | History | License / attribution | Reliability, limitations and recommended Milestone 003 role |
|---|---|---|---|---|---|---|---|---|---|---|
| [RIPEstat](https://stat.ripe.net/) / [Data API docs](https://stat.ripe.net/docs/data-api/ripestat-data-api) | RIPE NCC | Derived resource, ASN, prefix, routing, and historical views; varies by data call | Yes, per supported data call | Yes, per supported data call | JSON data API; interactive web application | Public API access is exposed without an API-key workflow for ordinary data calls; no blanket unrestricted reuse finding | Numeric public quota not verified; do not assume unlimited | API results include call-specific query/build times; exact freshness depends on data call and underlying source | Partial; supported endpoints and retention are call-specific | RIPE NCC terms apply; no blanket license for API output verified. Attribute upstream source as documented | Derived API evidence, not direct collector evidence. May consume or summarize RIS/RouteViews data. Preserve lineage; do not count it as an independent confirmation when the upstream source overlaps or is unknown. |
| [RIPE RIS Raw Data](https://ris.ripe.net/docs/mrt/) / [RIS Live](https://ris-live.ripe.net/) | RIPE NCC | BGP route collector MRT dumps, updates, real-time JSON feed | Yes | Yes | Public MRT archives; RIS Live JSON-over-WebSocket | Publicly reachable feed/archive documentation; no credential requirement identified for ordinary access. Public access is not a reuse license | Numeric quota not verified; live feed is shared infrastructure | Official MRT docs: dumps every 8 hours, updates every 5 minutes. RIS Live is real-time; event time must be retained | Yes, per collector/date archive | Explicit blanket redistribution license not found in reviewed pages; preserve RIPE attribution and check exact terms before reuse | Collector-scoped observations with incomplete vantage coverage. Preserve collector, peer, prefix, origin set, event and retrieval times. RIS beacons must be distinguished. See [independence specification](./bgp-evidence-independence.md). |
| [RouteViews archive](https://archive.routeviews.org/) / [BGP data index](https://archive.routeviews.org/bgpdata/) | University of Oregon Route Views Project | BGP RIB and update archives in MRT, across collectors | Yes, collector/file dependent | Yes, collector/file dependent | Public HTTP archive listing and downloadable files observed | Public archive access observed; no credentials identified. No conclusion that all use/redistribution is free | Numeric quota not verified | Files are time-stamped. A universal update schedule was not verified from accessible current project documentation | Yes, archived per collector/time | Explicit current archive reuse license/terms not located; verify before storing/redistributing | Different product/provider does not guarantee independent evidence; peers and upstream paths may overlap with RIS. Preserve collector/peer/time metadata and deduplicate only with provenance. |
| [IANA RDAP bootstrap](https://www.iana.org/assignments/rdap-dns/rdap-dns.xhtml) ([IPv4 JSON](https://data.iana.org/rdap/ipv4.json), [IPv6 JSON](https://data.iana.org/rdap/ipv6.json), [ASN JSON](https://data.iana.org/rdap/asn.json)) | IANA / ICANN | Resource-to-authoritative-RDAP-service bootstrap | Yes | Yes | Machine-readable JSON over HTTPS | Public bootstrap data; no credentials needed for retrieval | No numeric limit verified | JSON contains publication metadata; update/cache policy follows RFC 9224 and registry publication, not a query-data freshness SLA | Change history can be retained by consumer; bootstrap itself is current mapping | IANA registry documentation applies; do not infer license for RIR response data from bootstrap file | Essential routing layer for choosing an RIR RDAP service. Bootstrap identifies service authority, not allocation ownership or BGP origin. |
| [ARIN RDAP](https://rdap.arin.net/registry/) / [overview](https://www.arin.net/resources/registry/whois/rdap/) | ARIN | Network, autnum, entity registration objects and events | Yes | Yes | RDAP HTTPS endpoint; downloadable bulk data not assumed | Public object lookup; ARIN Whois Terms apply to Whois service use, including use of registry data. Terms allow stated network operations/scientific research but prohibit certain commercial uses | Numeric RDAP limit not verified here; follow current ARIN policies | Object-level registration/last-changed events may exist; no universal freshness commitment verified | Object events/changes as exposed; historical completeness not guaranteed | ARIN terms restrict uses and public republication; no open-data license assumed | Authoritative for ARIN-served registry objects. Treat the registrant as a registration claim, not necessarily current operator/ISP. Obtain permission before republishing data. |
| [APNIC RDAP](https://rdap.apnic.net/) / [Whois acceptable-use and copyright](https://www.apnic.net/manage-ip/using-whois/bulk-access/copyright/) | APNIC | Network, autnum, entity registration | Yes | Yes | RDAP endpoint; Whois database terms also published | Public RDAP endpoint does not mean unrestricted reuse; do not assume RDAP exemption | Numeric query limit not verified | Object dates may be present; service-wide freshness not verified | Per-object/historical support must be verified | APNIC Whois terms explicitly prohibit using the database to map IP addresses to geographic locations. Whether RDAP is covered is unresolved and must not be presumed exempt | **Hard implementation gate: BLOCKED** for geographic correlation until written APNIC clarification/permission explicitly addresses RDAP, geographic association, storage and publication. Do not silently substitute another RIR. |
| [RIPE NCC RDAP](https://rdap.db.ripe.net/) / [Database terms](https://www.ripe.net/manage-ips-and-asns/db/support/documentation/terms/) / [AUP](https://www.ripe.net/manage-ips-and-asns/db/support/documentation/ripe-database-acceptable-use-policy/) | RIPE NCC | Network, autnum and entity registration objects | Yes | Yes | Public RDAP endpoint; registry database services | Terms and AUP both apply | Ordinary query count: unlimited subject to reasonable use. Separate personal-data limits: 1,000 personal-data results per 24 hours per IP or account; proxy IP limit 20,000 per 24 hours. Maximum three simultaneous connections. These limits do not grant bulk extraction/reuse rights. | Object event/last-modified data may be present; no global freshness promise verified | Some object history/events; not a complete historical archive guarantee | Significant-part copying and bulk reuse/redistribution restrictions remain applicable under the Terms; query caps are not a reuse license | Use only after the precise query, retention, and publication scope is reviewed. Apply reasonable-use controls and personal-data limits. |
| [LACNIC RDAP](https://rdap.lacnic.net/rdap/) / [service page](https://www.lacnic.net/registration-data-access-protocol) | LACNIC | Network, autnum and entity registration objects | Yes | Yes | Public RDAP endpoint | Public service observed; endpoint terms apply | Numeric limit not verified | Object dates may be available; global freshness/update commitment not verified | Per-object events where supplied; archive retention not verified | Service terms must be reviewed; no blanket redistribution license inferred | Authoritative for LACNIC-served registration objects. Treat missing fields and object dates as source-specific. |
| [AFRINIC RDAP](https://rdap.afrinic.net/rdap/) / [help](https://rdap.afrinic.net/rdap/help) / [terms](https://afrinic.net/whois-terms) | AFRINIC | Network, autnum and entity registration objects | Yes | Yes | Public RDAP endpoint | Public lookup subject to AFRINIC terms | Numeric limit not verified | No global update SLA verified | Object history depends on response | AFRINIC terms apply; no blanket redistribution license assumed | Authoritative for AFRINIC-served objects; check current terms, availability and response semantics before using. |
| [NRO RIR statistics](https://www.nro.net/about/rirs/statistics/) / [extended delegated report](https://ftp.ripe.net/pub/stats/ripencc/nro-stats/latest/nro-delegated-stats) | Number Resource Organization and RIRs | Delegated IPv4, IPv6, ASN resources, registry, country, size/date/status | Yes | Yes | Downloadable daily extended report and README | Public research-oriented report; no credential requirement observed | Not applicable as a file download quota; server limits not documented in reviewed page | NRO page describes report as daily updated; use file header/date to establish retrieved snapshot | Archived reports may be available by RIR; retention differs | No blanket redistribution license verified in reviewed page; preserve source and inspect report README/individual RIR conditions | Good broad allocation baseline and status inventory. Delegation/country is not current use, routing, endpoint geography, or ISP. |
| [PeeringDB](https://docs.peeringdb.com/) / [API](https://www.peeringdb.com/apidocs/) / [AUP](https://www.peeringdb.com/aup) | PeeringDB community | Network/ASN names, facilities, exchange and peering/interconnection data; community maintained | Yes, ASN/network context | Yes, ASN/network context | Public API; local replication/download available subject to policy | API availability is not blanket permission for bulk download/republication. AUP discusses Internet operational/research uses and evaluates requests | Explicit numeric API limit not found in reviewed AUP/docs | User-maintained; no formal update SLA found | Snapshots/archives may exist; API does not guarantee historical truth | AUP restricts reproduction/storage/transfer and bulk sharing absent approval; ask for approval for bulk use | Optional network-operator context only. Not authoritative for registration, BGP routing, subscriber service, or physical location. |
| [BGP.tools](https://bgp.tools/) | Independent service; precise legal entity/terms not verified in reviewed public pages | Public BGP/ASN/route presentation | Likely both, but per-service coverage not verified | Likely both, but per-service coverage not verified | Website available; API documentation/terms were not verifiable without login/redirect | Do not assume free API or unrestricted use | Not verified | Not verified | Not verified | License/attribution not verified | Exclude from initial engine. Reconsider only after obtaining public terms, API contract, freshness, and reuse permission. |
| [CAIDA AS Rank](https://asrank.caida.org/) / [catalog](https://www.caida.org/catalog/datasets/as-organizations/) | CAIDA, UC San Diego | AS/organization graph and customer-cone topology ranking derived from measurement/BGP sources | Yes, ASN topology | Yes, ASN topology | Public website and dataset catalogs; exact artifact access varies | Access/terms are specific to dataset and artifact | Numeric API/download limit not verified | Snapshot-specific, varies by dataset | Historical snapshots may be published; verify per artifact | Per-dataset terms/license and attribution must be checked; no blanket CAIDA license assumed | Useful for topology/customer-cone/organization grouping, not registration authority or traffic/revenue/retail ISP identification. |

## Interpretation of “free”

This design means **no paid provider is required for the proposed initial
research path**, not that every source has unlimited access or unrestricted
redistribution. RDAP and public BGP feeds are reachable without a paid
subscription in ordinary documented access paths, while their use and reuse
remain governed by service-specific terms. RIR data is not one uniform
license. APNIC's IP-to-geography restriction and RIPE/ARIN reuse constraints
must be treated as implementation gates.

## RIPE Database AUP: current limits reviewed 2026-12-05

The published [RIPE Database AUP](https://www.ripe.net/manage-ips-and-asns/db/support/documentation/ripe-database-acceptable-use-policy/)
lists ordinary query counts as unlimited, but explicitly subjects unlimited
access to **reasonable use**; RIPE NCC may slow or block access that risks
service disruption or otherwise abuses the service. Personal-data result
limits are distinct from ordinary query counts:

- 1,000 personal-data result sets per 24 hours for queries counted to an IP
  address;
- 20,000 personal-data result sets per 24 hours for a proxy IP address;
- 1,000 personal-data result sets per 24 hours for a RIPE NCC Access Account;
- three simultaneous connections to the RIPE Database server.

The AUP's counting rules distinguish a logged-in Access Account from the
client IP. The exact counter/recovery behavior is described in the AUP
footnotes. Enforce both the [Database Terms and Conditions](https://www.ripe.net/manage-ips-and-asns/db/support/documentation/terms/)
and AUP. Unlimited ordinary query counts are not unlimited data extraction,
bulk copying, retention, or reuse permission. The project permission status
remains `PENDING_CLARIFICATION`; see the
[permission matrix](./source-permission-matrix.md).

## Recommended source roles

| Role | Primary | Additional / alternative source | Do not infer |
|---|---|---|---|
| IP allocation / registration | IANA bootstrap + authoritative RIR RDAP | NRO delegated statistics | Registration is not current route/origin or ISP-to-user evidence |
| ASN registration | RIR RDAP autnum object | NRO ASN delegation / CAIDA org context | ASN description is not necessarily a retail provider |
| Current and historical BGP | RIPE RIS collectors/RIS Live | RouteViews collector archives; RIPEstat derived view | These products are not presumed independent; one collector is not the whole Internet |
| Operator context | RDAP registered entities with caveats | PeeringDB, CAIDA AS Rank | Neither establishes the actual ISP serving a particular device |

## Access and terms gate before implementation

1. Reopen current terms for the exact APIs and data artifacts to be used.
2. Obtain APNIC clarification/permission before using APNIC Whois-derived
   registration data in a workflow that maps IPs to geographic associations.
3. Keep requests low-volume and per-resource; honor AUPs and service responses.
4. Do not mirror or redistribute a registry or PeeringDB database without
   explicit permission.
5. For RIS/RouteViews/CAIDA outputs, capture the particular artifact's
   publication date, source terms, attribution statement and any restrictions
   before retention/publication.
6. Preserve upstream lineage for RIPEstat and all BGP records; do not count
   different products as independent evidence without a documented distinct
   vantage/source basis. See
   [bgp-evidence-independence.md](./bgp-evidence-independence.md).
7. Keep all source use disabled until the permission matrix records a
   supported status for the exact intended query, retention, and publication
   scope. APNIC remains blocked pending written clarification/permission.
