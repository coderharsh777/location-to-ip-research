# Milestone 003 — Threat Model

## Scope

This threat model covers passive retrieval and correlation of public RIR,
RDAP, BGP, operator-directory and geographic-dataset evidence. It does not
authorize scanning, probing, or interaction with candidate IP addresses.

## Assets and trust boundaries

### Assets

- Candidate range and geographic association provenance.
- Raw or normalized registry/BGP evidence and timestamps.
- Source terms and attribution records.
- Correlation results and derived classifications.
- Any cached response, API configuration, and logs.

### Trust boundaries

1. Existing project CSV/manifests to correlation service.
2. Correlation service to external source domains and bootstrap redirects.
3. Raw source payload to parser/normalizer.
4. Evidence records to report/export/user interpretation.
5. Optional local cache to future API/dashboard (not in this phase).

## Threats, impacts, and controls

| Threat | Impact / failure mode | Recommended controls |
|---|---|---|
| Stale or withdrawn BGP announcement | Old origin shown as current; misattribution | Preserve event/RIB timestamps, source, collector, and time-window; reconstruct only from complete RIB plus updates; mark stale/unknown explicitly |
| Collector coverage gap | Absence interpreted as globally unrouted | Scope “not observed” to collector/source/query window; use a second independent collector where justified; never assert global absence |
| MOAS or route leak | Single origin selected and alternatives hidden | Preserve complete origin set, source AS path and observations; emit `MULTIPLE_ORIGIN_AS`; do not select a winner silently |
| Registration lag or incorrect record | Registered holder treated as current operator | Store registry source and record dates; compare with routing separately; label registered organization accurately |
| Allocation/country misread as location | Delegation country treated as physical device geography | Document delegated statistics as allocation records; keep them separate from DB-IP and physical geography |
| Organization/ASN role confusion | Transit, hosting, enterprise or parent organization called retail ISP | Separate `registered_holder`, `origin_asn`, `network_operator`, and `access_isp`; unknown unless source supports classification |
| Malicious or malformed source payload | Parser crash, incorrect evidence, unsafe links | HTTPS where available; bounded response sizes/timeouts; strict schemas, address validation, content type checks; retain error state |
| RDAP referral/bootstrap abuse | Server-side request forgery or unexpected host access | Validate IANA bootstrap format; allowlist supported HTTPS origins; constrain redirects and ports; never accept arbitrary user URLs |
| Rate-limit/AUP violation | Service denial, access blocked, terms breach | Enforce both RIPE Database Terms and AUP; ordinary query counts are unlimited only subject to reasonable use; separately enforce 1,000 personal-data results/24 hours per IP or account, 20,000/24 hours per proxy IP, and three simultaneous connections; honor source policies, `429`/`Retry-After`, and use bounded retries |
| Restricted data caching/republication | Legal/contractual breach and privacy harm | Per-source retention policy; minimum fields; no bulk mirroring by default; approval gates for APNIC, RIPE, ARIN and PeeringDB |
| APNIC geographic-use restriction | Use of Whois data in geo-correlated workflow violates terms | Do not use APNIC Whois-derived data for IP-to-geography correlation unless APNIC confirms permission in writing; record decision/version |
| PeeringDB bulk-use restriction | Unapproved local database copy or redistribution | Use only permitted query patterns; seek written approval for bulk replication/transfer; maintain AUP provenance |
| BGP.tools undocumented API/terms | Unapproved scraping/API use or unclear data rights | Exclude until API, license, quota and freshness terms are public and reviewed |
| CAIDA dataset-specific terms overlooked | Unlicensed or out-of-scope use of a snapshot | Review exact catalog entry, README, terms and attribution before each chosen artifact |
| Candidate truncation bias | Results represent early dataset matches, not all geographic candidates | Carry `candidates_truncated`, totals and family counts; mark correlation batch partial; never call returned candidates exhaustive |
| Cross-source false corroboration | RIPEstat, RIS, and RouteViews products overlap in upstream observations but appear independent | Record product, upstream lineage, collector, peer, prefix, origin set, event and retrieval times; unknown lineage remains unknown; deduplicate exact semantic duplicates and do not double-count related observations |
| Timestamp confusion | Retrieval time reported as observation/update time | Separate `retrieved_at_utc`, `observed_at_utc`, and `source_updated_at_utc`; preserve source timezone/raw time |
| Incorrect prefix/range join | More-specific route assigned to full candidate range | Inclusive integer intersections, same-family checks, per-prefix subrange references; no address expansion |
| Arbitrary confidence score | False precision and misleading research claims | No percentages; separate quality/agreement/freshness/confidence dimensions with evidence-backed reasons |
| Sensitive contact data overcollection | Unnecessary personal information exposure | Retain only required organization/network fields; honor redaction; avoid logging contact details; establish retention/deletion policy |
| Cache or log leakage | Dataset paths, query inputs, or registry data disclosed | Local-only default, access controls, redact logs, document retention, do not store secrets in source |

## Abuse cases and secure behavior

- A malformed bootstrap entry must fail closed rather than redirect to an
  arbitrary host.
- A source timeout or 429 must be returned as a source error/limited result,
  not `NO_ROUTING_EVIDENCE`.
- An empty result is scoped to the source, collector, query, and time window;
  it must not be reported as proof that no route exists.
- A missing BGP prefix must not be interpreted as unallocated.
- A BGP origin associated with an intersecting prefix must not be represented
  as owning or serving the full candidate range.
- APNIC Whois-derived registration data must not be used for geographic
  correlation unless written clarification/permission explicitly covers the
  use; do not assume RDAP exemption or substitute another RIR silently.
- A checksum copied from a manifest must not be described as recomputed or
  verified during retrieval.
- Any report with a truncated candidate input must carry an explicit
  incomplete-input banner and counts.
- No adapter may open a socket to candidate start/end addresses. Only
  approved source service endpoints are in scope.

## Residual risk

Public routing and registration datasets are incomplete, temporally variable,
and governed by different terms. No technical control can make these
observations equivalent to ground truth about an endpoint, organization
relationship, or physical location. Human review and careful language remain
necessary.

See the [source permission matrix](./source-permission-matrix.md) for
source-specific gates and the
[design remediation report](./design-remediation-report.md) for unresolved
questions. No adapter is production-approved by this threat model.
