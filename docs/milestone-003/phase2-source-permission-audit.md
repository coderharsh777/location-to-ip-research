# Milestone 003 — Phase 2 Source Permission Audit

**Status:** `PHASE_2_PREPARATION_COMPLETE_IMPLEMENTATION_NOT_AUTHORIZED`

**Audit scope:** Project documentation review only. This is a source-by-source
compliance readiness assessment for future Milestone 003 Phase 2 and later
source work. It does not grant permission, authorize implementation, permit
retrieval, or authorize Phases 2–4.

## 1. Executive summary

No source in the existing project permission matrix is approved for the
project's intended geographic-correlation use. The matrix is the controlling
project-side source-use gate, and the implementation plan prohibits adapter
enablement while a source is `PENDING_CLARIFICATION`, `BLOCKED`, or
`NOT_REVIEWED`.

The recorded state is:

- **PENDING_CLARIFICATION:** IANA RDAP bootstrap, ARIN RDAP, RIPE NCC RDAP,
  RIPE RIS, RIPEstat, RouteViews, NRO/RIR delegated statistics, PeeringDB,
  and BGP.tools.
- **BLOCKED:** APNIC RDAP/Whois.
- **NOT_REVIEWED:** AFRINIC RDAP, LACNIC RDAP, and CAIDA AS Rank.

The current source evidence is not sufficient for implementation. Public
availability, documented endpoints, and accessible public pages are not
treated as permission for querying, transient processing, persistent storage,
derived geographic analysis, or publication.

For future work, the highest-priority evidence gap is not software readiness:
it is documented authority for each required operation and an approval record
that is specific to the selected endpoint, artifact, retention period, derived
output, and publication scope.

## 2. Scope and limitations

This audit uses only evidence already found in these project documents:

- `source-permission-matrix.md`
- `research.md`
- `references.md`
- `implementation-plan.md`
- `architecture.md`
- `bgp-evidence-independence.md`
- `phase1-closure-report.md`

No external source was accessed, no HTTP request or network connection was
made, no data was downloaded, no credential was used, and no source adapter
was created. URLs are reproduced as existing project documentation references;
their live terms were not independently revisited for this audit. A future
implementation stage must reopen and verify the exact live terms and artifact
conditions as required by the implementation plan.

`UNKNOWN` means that the existing project documentation does not establish the
fact. `NOT_VERIFIED` means that a source or artifact may have been named or
publicly reachable in the project record, but the project's existing evidence
does not verify the permission fact. These labels are intentionally used
instead of inference.

APNIC must remain `BLOCKED`. AFRINIC and LACNIC must remain `NOT_REVIEWED`.
No source status is changed in this report or in the source-permission matrix.
Phases 2–4 remain unapproved.

## 3. Source-by-source audit table

| Source | Official source/operator | Existing terms/AUP reference | Intended data and documented use | Query/download restrictions | Storage and retention conditions | Derived/publication restrictions | Geographic-correlation permission status | Written clarification required? | Current implementation readiness | Exact missing evidence |
|---|---|---|---|---|---|---|---|---|---|---|
| IANA RDAP bootstrap | IANA / ICANN | IANA RDAP registry; RFC 9224. Exact reuse terms not assessed as a project license. | Registry-service discovery for IPv4, IPv6, and ASN; it selects a RIR RDAP service and is not registration or BGP evidence. | Public HTTPS endpoints are documented, but no project-specific quota is verified. | Matrix permits retaining only the required bootstrap version/date and source reference; longer or snapshot retention is not established. | Bootstrap access does not grant rights to RIR responses or imply derived-data reuse. IANA terms for storage/publication are unresolved. | `PENDING_CLARIFICATION`. No source-specific approval. | Yes, to confirm terms and attribution for storing and publishing bootstrap snapshots. | **NOT_READY** | Exact IANA terms decision for snapshot/metadata storage, attribution, caching, derived use, and publication; owner, date, scope, and restrictions. |
| ARIN RDAP | ARIN | ARIN Whois Service Terms of Use and applicable RDAP policies. | Low-volume resource/autnum registration correlation. | No numeric RDAP quota is verified in the existing record. | Terms and retention permissions have not been established for raw, normalized, cache, snapshot, or audit data. | Terms may restrict public republication and public availability of database data. Intended derivative scope is unresolved. | `PENDING_CLARIFICATION`. Public endpoint access does not constitute approval. | Yes, to confirm the terms apply to intended RDAP use, retention, derivatives, and publication. | **NOT_READY** | Written or documented ARIN terms decision covering query volume/rate, transient processing, field minimization, retention duration, derived correlation, and publication; plus project approval record. |
| RIPE NCC RDAP | RIPE NCC | RIPE Database Terms and Conditions; RIPE Database Acceptable Use Policy. | Low-volume registration correlation; no bulk extraction. | Ordinary queries are documented as unlimited subject to reasonable use. Personal-data results: 1,000/24h per client IP or account; 20,000/24h per proxy IP; 3 simultaneous connections. Numeric limits do not cover artifact reuse. | Significant-part copying is restricted; retention and processing for this workflow require review. | Bulk repackaging, downloading, compilation, redistribution, or reuse may require permission or an applicable exception. | `PENDING_CLARIFICATION`. Registration use is not approved. | Yes, to confirm the proposed query/retention/derived/publication scope and to record a terms decision. | **NOT_READY** | A documented RIPE terms decision for exact query patterns, personal-data controls, field retention, caches/snapshots, derived outputs, attribution, and publication; evidence reviewed and approval owner. |
| APNIC RDAP | APNIC | APNIC RDAP endpoint; APNIC Whois acceptable-use/copyright page. RDAP applicability of the geographic-location prohibition is unresolved. | Would otherwise provide registration evidence for geographic candidates. | Public access is documented, but it does not waive APNIC restrictions. | No use or retention is allowed for this geographic workflow until written clarification/permission exists. | No geographic-correlation use or publication is allowed until written clarification/permission exists. | `BLOCKED`. APNIC remains excluded. | **Yes, mandatory written clarification/permission.** | **BLOCKED** | An explicit written APNIC determination or permission covering RDAP versus Whois applicability, geographic association, queries, transient processing, storage, derived correlation, attribution, and publication. |
| AFRINIC RDAP | AFRINIC | AFRINIC RDAP help and AFRINIC Whois/RDAP terms references. Existing details are not fully reviewed for this project use. | Intended low-volume resource/autnum registration correlation. | `NOT_REVIEWED`; all access and retrieval, including network queries and downloads, is prohibited pending evidence. | `NOT_REVIEWED`; transient processing, in-memory normalization, persistent storage, caching, snapshots, and audit retention are prohibited. | `NOT_REVIEWED`; derived analysis and publication/redistribution are prohibited until owner approval/evidence. | `NOT_REVIEWED` for geographic correlation. | Yes, after current terms are reviewed. | **NOT_READY / NOT_REVIEWED** | Current RDAP-specific terms and documented owner approval for exact query, transient processing, storage, derived analysis, and publication operations. |
| LACNIC RDAP | LACNIC | LACNIC RDAP service and RDAP information page. Endpoint terms are not fully reviewed for this use. | Intended low-volume resource/autnum registration correlation. | `NOT_REVIEWED`; all access and retrieval, including network queries and downloads, are prohibited pending evidence. | `NOT_REVIEWED`; transient processing, persistent storage, caching, snapshots, and audit retention are prohibited. | `NOT_REVIEWED`; derived analysis and publication/redistribution are prohibited until owner approval/evidence. | `NOT_REVIEWED` for geographic correlation. | Yes, after current terms are reviewed. | **NOT_READY / NOT_REVIEWED** | Current RDAP-specific terms and documented owner approval for exact query, transient processing, storage, derived analysis, and publication operations. |
| NRO/RIR delegated statistics | NRO, with underlying RIR delegated report artifacts | NRO statistics page and delegated-report README. Dataset-specific license/attribution is not verified. | Dated IPv4/IPv6/ASN allocation context only; not routing or current operator evidence. | Public report access is noted; hosting limits and exact permitted download behavior are undocumented. | Snapshot, archive, cache, audit, and retention terms are unresolved. | No blanket redistribution license or public publication right is established. | `PENDING_CLARIFICATION` for use in geographic-correlation evidence. | Yes, for artifact and reuse scope. | **NOT_READY** | Select one exact dated report and verify report README/license/attribution, update date, download/query limits, snapshot retention, archive retention, and redistribution rights. |
| RIPE RIS | RIPE NCC | RIS Live and RIS MRT documentation. RIS/RIS Live reuse terms and artifact conditions are not fully established. | Collector-scoped BGP route observations; RIS Live or selected MRT RIB/update files. | Shared live feed/archive access is noted; numeric quota is not verified. | No bulk mirror or long-term archive is authorized until exact artifact terms are reviewed. | No blanket redistribution license is verified. | `PENDING_CLARIFICATION`. Routing evidence is separate from geographic proof and also requires source permission. | Yes, for exact feed/archive reuse and publication. | **NOT_READY** | Exact artifact/API terms, download or connection limits, beacon handling, retention/caching, attribution, upstream lineage, and publication rights. |
| RIPEstat | RIPE NCC | RIPEstat public portal and data API documentation. Upstream terms and endpoint-specific rights are unresolved. | Optional derived routing/context observations; never interchangeable with direct RIS or RouteViews evidence. | Public data-call access is noted; numeric quota is not verified. | Endpoint-specific retention is unresolved. | No blanket re-publication right is established. | `PENDING_CLARIFICATION`. | Yes, for each selected data call. | **NOT_READY** | Exact data-call terms, upstream collector lineage, deduplication basis, rate policy, response retention, attribution, derived-output rules, and publication rights. |
| RouteViews | University of Oregon / RouteViews | RouteViews archive root and BGP data index. Project/data artifact terms are not established. | Collector-scoped routing observations and historical comparison using selected MRT archive files. | Public archive listing is noted; download limits and exact update cadence are not fully documented. | No bulk mirror or long-term archive until exact artifact terms are reviewed. | No current blanket reuse license is verified. | `PENDING_CLARIFICATION`. Routing evidence is not geographic proof. | Yes, for archive terms and reuse scope. | **NOT_READY** | Exact artifact terms, update cadence, collector/file coverage, download limits, attribution, retention, cache, and redistribution rights. |
| PeeringDB | PeeringDB | PeeringDB API and Acceptable Use Policy. | Optional community-maintained operator/interconnection context; not proof of service or physical endpoint location. | Public API access does not establish bulk-use rights; numeric limits are unverified. | AUP limits reproduction/storage/transfer; permitted retention has not been established. | Bulk reproduction/transfer may require permission. Derived publication rules are unresolved. | `PENDING_CLARIFICATION` as optional operator context. | Yes, to confirm API, retention, caching, bulk use, and derived publication. | **NOT_READY** | Documented AUP decision for API scope/rate, retained fields, cache duration, bulk replication, derived correlation, attribution, and publication. |
| CAIDA AS Rank | CAIDA | AS Rank page and AS-organizations catalog. Dataset-specific terms/README are not established in the existing review. | Optional topology/organization context; explicitly not traffic, users, subscriber ISP, or traffic ranking evidence. | `NOT_REVIEWED` artifact-specific access. | Artifact-specific retention is unresolved. | Artifact-specific license/attribution and publication restrictions are unresolved. | `NOT_REVIEWED`. | Yes, after selecting an exact dataset artifact and reviewing it. | **NOT_READY / NOT_REVIEWED** | Exact dataset artifact, access terms, license, snapshot cadence, retention, attribution, derived-use, and publication rights, plus approval record. |
| BGP.tools | BGP.tools | No API terms or reuse conditions verified in existing project records. | Excluded from the initial source set; would provide public route/ASN presentation if later verified. | Public website availability is known; API access, contract, and limits are unknown. | Unknown; scraping or raw retention is prohibited by the current gate unless terms permit. | Unknown; no re-publication or reuse is assumed. | `PENDING_CLARIFICATION`; implementation is also operationally excluded by project policy. | Yes, likely written or documented terms clarification. | **NOT_READY / EXCLUDED** | Legal operator identity; exact API contract; upstream lineage; rate/freshness; legal terms/license; attribution; storage; redistribution; and project owner approval. |

## 4. Permission gaps

The following gaps are common across the source set:

1. **No source has an `APPROVED` or `APPROVED_WITH_LIMITS` project record.**
2. **Operation-level permission is not documented for all of query,
   transient processing, persistent storage, derived analysis, and
   publication/redistribution.**
3. **Public access is not evidence of license or permission.** The existing
   docs repeatedly state this and it applies throughout this audit.
4. **Numeric quotas are incomplete.** The RIPE Database rules are documented;
   numeric limits for many other services are unknown or unverified.
5. **Retention periods are not established.** Raw payloads, normalized rows,
   caches, snapshots, audit records, and derived outputs need source-specific
   treatment.
6. **Publication and redistribution rights are unresolved or restricted** for
   most sources.
7. **Geographic-correlation permission is not established** for any source.
   Even a permitted registration or routing lookup would not automatically
   permit its use to infer a physical location.
8. **BGP lineage and deduplication evidence is insufficient.** RIPEstat cannot
   be counted as independent of direct RIS/RouteViews evidence unless upstream
   lineage is documented.
9. **Artifact selection is incomplete.** CAIDA, RouteViews, RIS, and NRO/RIR
   data need exact artifact/API names rather than general service categories.

## 5. Required written clarifications

The mandatory APNIC clarification is:

- whether its Whois geographic-location prohibition also applies to RDAP;
- whether the project's candidate-range geographic-correlation workflow is
  permitted;
- whether queries, transient processing, storage, derived correlation, and
  publication/redistribution are separately permitted;
- any field, volume, attribution, or retention conditions.

Additional written or documented source-owner clarification is required where
the project uses terms/lifecycle decisions that are not currently recorded:

- ARIN: exact RDAP, derived-data, retention, and republication scope.
- RIPE NCC: proposed RDAP and aggregate reuse scope; not merely query volume.
- AFRINIC: current RDAP-specific terms and owner approval for every operation.
- LACNIC: current RDAP-specific terms and owner approval for every operation.
- RIS: reuse/retention rights for the selected live or MRT artifact.
- RouteViews: reuse/retention rights for the selected exact archive artifact.
- RIPEstat: data-call, upstream lineage, retention, and output rights.
- PeeringDB: API scope, bulk reproduction/transfer, caching, and publication.
- NRO/RIR: exact report license/attribution and retention/republication scope.
- CAIDA: exact selected artifact terms and reuse scope.
- BGP.tools: terms, operator identity, API contract, lineage, limits, and reuse
  if it is ever reconsidered.

IANA clarification is not a substitute for RIR permission. A bootstrap approval
or IANA terms review does not clear any selected RDAP service.

## 6. Evidence required before implementation

Before any source adapter or source operation may be implemented or enabled,
the project needs one operation-level approval record per selected source and
operation. Each record must contain:

1. decision owner;
2. evidence reviewed;
3. exact endpoint or dated artifact;
4. query/download pattern and volume/rate policy;
5. transient-processing scope;
6. persistent-storage scope and retention duration;
7. derived-analysis scope;
8. publication/redistribution scope;
9. attribution and output wording obligations;
10. review date and next-review or expiry date, if applicable;
11. applicable terms, AUP, license, artifact README, or written clarification.

For RDAP, this evidence must cover IANA bootstrap separately from each RIR
registration service. For BGP sources, it must cover the exact live feed or
archive artifact and preserve collector, peer, prefix, origin, event time,
retrieval time, and lineage metadata. For NRO/RIR statistics, it must identify
the exact report/version and snapshot date.

`PENDING_CLARIFICATION`, `BLOCKED`, `NOT_REVIEWED`, and `UNKNOWN` must make
the relevant adapter or operation fail closed.

## 7. Recommended approval sequence

The sequence below is a recommendation for evidence collection only; it does
not authorize implementation.

1. **Confirm project-owner scope and permitted output.** Define whether Phase 2
   is a synthetic-only phase or is genuinely expected to add a real source.
   The current preparation boundary explicitly remains implementation-blocked.
2. **Resolve IANA bootstrap terms.** It is a small but required service-
   discovery prerequisite for RDAP, and it remains pending clarification.
3. **Prefer one initial NRO/RIR report or one already-cleared RIR RDAP source**
   once exact operation-level evidence exists. Do not select multiple sources
   before their terms are resolved.
4. **Resolve RIPE RDAP and operational controls.** It has more documented
   query detail than some sources, but ordinary-query allowances do not grant
   retention, bulk reuse, or redistribution.
5. **Resolve ARIN RDAP** if it is the selected first registry source.
6. **Document AFRINIC and LACNIC terms decisions** if either region is
   selected; keep both `NOT_REVIEWED` until owner approval evidence exists.
7. **Keep APNIC blocked** unless and until mandatory written clarification
   expressly permits the full geographic workflow. Do not substitute another
   RIR's record.
8. **Resolve NRO/RIR delegated-statistics or the first selected BGP source**
   according to the chosen Phase 2/4 scope. These are independently
   authorized phases and must not be treated as cleared by one another.
9. **Resolve RIPE RIS or RouteViews** only after exact artifact/API, retention,
   attribution, and publication scope are documented.
10. **Review RIPEstat last among routing context sources**, because it is a
    derived product and upstream lineage must be known for independence.
11. **Defer PeeringDB and CAIDA** until their use is limited to optional
    context and exact terms are approved.
12. **Exclude BGP.tools** unless all missing evidence is documented and project
    owner approval is granted.

## 8. Explicit STOP conditions

Implementation or retrieval must stop if:

- the source status is not approved for the exact operation;
- APNIC is selected for geographic correlation before explicit written
  clearance exists;
- AFRINIC or LACNIC is queried or loaded while either remains `NOT_REVIEWED`;
- IANA bootstrap is used as permission for an RIR's data;
- public endpoint reachability or a successful download is treated as a
  license;
- retention, caching, derived analysis, or publication is not separately
  cleared;
- source terms are ambiguous, expired, or not documented for the exact
  artifact/API;
- exact rate, personal-data, download, or reuse limits cannot be enforced;
- RIPEstat lineage is unknown and it is counted as independent evidence;
- RIS/RouteViews provenance is unknown and related observations are counted
  as independent;
- a registry, ASN, route, or network directory claim is converted into a
  physical location or subscriber-ISP claim;
- the project attempts live lookup, external dataset download, archive
  retrieval, feed connection, source adapter implementation, or credentials;
- no project-owner approval record identifies source scope and operation-level
  restrictions.

Phase 1 synthetic-only acceptance does not clear these conditions.

## 9. Final readiness decision

**Final status:** `PHASE_2_PREPARATION_COMPLETE_IMPLEMENTATION_NOT_AUTHORIZED`

The preparation audit is complete for the existing documented evidence. It
does not change the source-permission matrix and does not establish any
source approval. No source is ready for implementation on the evidence
currently recorded. APNIC remains blocked, AFRINIC and LACNIC remain
not reviewed, and Phases 2–4 remain blocked until separate source and
operation-level approval records are added.
