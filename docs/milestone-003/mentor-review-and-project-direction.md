# Milestone 003 — Mentor Review and Project Direction

**Status:** `MENTOR_REVIEW_DOCUMENT_COMPLETE_PHASE_2_NOT_AUTHORIZED`

**Review purpose:** Academic summary of completed work, current boundaries,
technical limitations, and decisions for mentor guidance.

## 1. Project objective and architecture

The Location-to-IP Research System separates geographic discovery from
correlation evidence. Milestone 001 validates a local DB-IP Lite-style dataset
and preserves uncertainty. Milestone 002 provides a streaming geographic
discovery engine that identifies IPv4 and IPv6 ranges associated with
coordinates supplied by the caller. Milestone 003 proposes separate allocation,
registration, ASN, BGP, and operator-context evidence rather than converting
all sources into a single ownership or ISP result.

The proposed architecture consumes the existing
`CANDIDATE_GEOGRAPHIC_ASSOCIATION` records from Milestone 002 and compares
inclusive family-aware ranges. It preserves source provenance, timestamps,
snapshot identity, conflicts, missing evidence, and source permission status.
RDAP registration, NRO/RIR allocation, BGP observations, and operator
directories remain distinct evidence classes.

The project does not probe candidate addresses. It does not infer physical
device location, subscriber identity, retail ISP service, or complete coverage
from registry or routing records.

## 2. Milestone 001 dataset validation results

Milestone 001 completed a full streaming validation of the local DB-IP
2026-10-style file. The documented run processed 7,786,864 records in
237.118 seconds:

- 3,620,434 IPv4 records;
- 4,166,430 IPv6 records;
- 7,786,864 valid records under the implemented structural checks;
- no malformed rows, invalid IP addresses, mixed families, reversed ranges,
  invalid coordinates, missing coordinates, or out-of-order ranges;
- 82 missing city values;
- 34,667 missing region values;
- 18 unknown `ZZ` country-code values.

The implemented overlap check found no overlapping range rows and no duplicate
ranges in the run. Duplicate detection was adjacency-limited, and overlap
counting was row-based rather than pairwise. These results are structural only.

The local file's release provenance and geographic accuracy were not certified.
The release identifier is inferred from the filename, and the source CSV has no
header or adjacent verified license/README metadata. The DB-IP official page
documents CC BY 4.0 for the Lite product, but local-artifact coverage remains
unconfirmed.

## 3. Milestone 002 geographic discovery results

Milestone 002 established an offline, streaming geographic-discovery engine
with:

- Haversine point-to-coordinate matching;
- inclusive IPv4/IPv6 range handling;
- original endpoint text preservation;
- candidate limits and truncation metadata;
- separate family counts and retained candidate arrays;
- dataset, manifest, path, checksum-status, and result-limit provenance;
- the result label `CANDIDATE_GEOGRAPHIC_ASSOCIATION`.

The synthetic discovery tests demonstrated the engine behavior:

- 8 fixture rows examined;
- 3 candidate matches;
- 2 IPv4 and 1 IPv6 candidate;
- correct handling of missing/invalid coordinates and invalid ranges;
- correct candidate-limit behavior;
- 3 matches found and 2 retained in the truncation case;
- `candidates_truncated` set when the result limit was reached.

The implementation does not establish physical location. A candidate is a
dataset record whose coordinate is within the requested radius. It is not a
verified network endpoint location or proof of device presence.

## 4. Milestone 003 Phase 1 synthetic correlation implementation

Phase 1 is accepted only as an offline synthetic implementation. It implemented:

- allocation, registration, ASN, BGP-observation, operator-context, and
  correlation evidence structures;
- family-aware inclusive range intersection;
- strict canonical CIDR validation;
- the five required synthetic range relationships;
- provenance, timestamp precision, conflicts, and candidate-truncation metadata;
- IPv4 and IPv6 integer-only range handling.

The closure report documents a full suite result of 73 tests passed, 0 failed,
and 0 errors. It also records successful Python syntax compilation for the
Phase 1 models, range service, and tests.

The closure report's Git traceability is limited: the Phase 1 implementation
occurred before Git metadata was available, and its post-implementation Git
baseline cannot prove historical unchanged status. The offline suite and
syntax validation are documented, while complete historical Git-based proof
remains unavailable.

Phase 1 did not implement source adapters, live retrieval, an evidence
evaluator, confidence scoring, source-authority selection, or source-
independence scoring.

## 5. Phase 2 source research and parser contract

The project completed a source-by-source permission audit and an NRO/RIR
delegated-statistics evaluation. It also created a parser contract design for
a future snapshot adapter.

The source audit found no source with project-specific approval for the
intended geographic-correlation use. NRO/RIR delegated statistics are
categorized as a potential dated allocation evidence source, but remain
`PENDING_CLARIFICATION`.

The parser contract defines future normalized fields and fail-closed behavior
for IPv4, IPv6, ASN, status, dates, snapshots, row provenance, duplicates,
conflicts, unknown formats, and malformed records. It does not implement a
parser or access a report.

The remaining Phase 2 requirements include exact report artifact and README
selection, format confirmation, license and attribution, download and
retention terms, derived-analysis permission, publication permission, and
operation-level approval records.

## 6. Current source permission matrix and Phase 2 NO-GO decision

The source permission matrix distinguishes:

- `APPROVED` or `APPROVED_WITH_LIMITS`: no current source has this status;
- `PENDING_CLARIFICATION`: IANA, ARIN, RIPE NCC, RIPE RIS, RIPEstat,
  RouteViews, NRO/RIR statistics, PeeringDB, and BGP.tools;
- `BLOCKED`: APNIC;
- `NOT_REVIEWED`: AFRINIC, LACNIC, and CAIDA.

Public accessibility or a successful download is not accepted as permission.
Approval must cover each operation: query/download, transient processing,
persistent storage, derived analysis, and publication/redistribution.

The Phase 2 implementation readiness review returns **NO-GO**. Documentation
and parser design do not constitute implementation readiness. Phase 2 may not
begin without explicit source approval, exact format evidence, operation-level
records, and separate project-owner authorization.

## 7. Technical limitations

### Dataset geographic association

DB-IP coordinates and city/region labels are approximate dataset associations.
They do not verify the physical location of an IP range, device, user, or
subscriber.

### Allocation evidence

NRO/RIR delegated statistics describe dated resource allocation or
delegation. They do not prove current routing, reassignment, service
operation, or physical location.

### ASN ownership

An ASN holder name or registered organization is not proof of retail ISP
service. Registered holder, origin ASN, network operator, transit provider,
and access ISP are separate roles.

### BGP observation

A BGP observation means that a specified collector saw a prefix with an
origin set at a time. It does not prove global reachability, device presence,
subscriber service, or that an origin serves the full candidate interval.
Missing observations are scoped negatives, not proof of global absence.

## 8. Decisions requiring mentor guidance

### Decision 1: NRO/RIR as the first external evidence source

Should mentor guidance support NRO/RIR delegated statistics as the first
external evidence source, subject to explicit approvals and exact-artifact
review?

The project identifies this source as conceptually suitable for dated
allocation evidence, not routing or location evidence. It remains
`PENDING_CLARIFICATION`, and no report or license has been approved.

### Decision 2: Required permission and source-use evidence

What permission evidence and governance process should be required before
implementation?

The project currently proposes operation-level approval records containing
the decision owner, evidence, exact source/artifact, permitted operations,
restrictions, review date, attribution, retention, and publication scope.
Mentor guidance is requested on whether this evidence standard is adequate,
whether additional institutional review is needed, and whether legal counsel
or a research supervisor should approve any selected source.

### Decision 3: Offline synthetic-only demonstration

Is an offline synthetic-only demonstration acceptable while external-source
permissions remain unresolved?

Phase 1 already followed this model and remains accepted at the
project/documentation level. A continuation of synthetic-only work may be
appropriate as an academic demonstration if it remains separate from live
source retrieval and source-specific implementation.

## 9. Recommended continuation plan, conditional on mentor approval

1. Continue offline synthetic work only until permissions are resolved.
2. Extend synthetic tests for the delegated-report contract without downloading
   or parsing real external data.
3. Keep allocation, registration, BGP, operator, and geographic evidence
   separate.
4. Preserve fail-closed permission checks and source status in every
   evidence record.
5. Ask for formal guidance on whether NRO/RIR should be selected as the first
   external source.
6. If mentor and project-owner direction are affirmative, obtain the exact
   NRO report, README, license, attribution, and operation-level terms.
7. Do not implement or retrieve data until the source matrix records
   documented approval and the project owner separately authorizes Phase 2.
8. Only after further approvals, proceed to individual RDAP and BGP phases,
   with APNIC excluded unless separately cleared in writing.
9. Preserve the existing 73-test baseline and run regression tests after any
   future approved implementation.

## 10. Risks, unresolved questions, and proposed academic contribution

### Risks

- geographic overinterpretation of approximate DB-IP associations;
- allocation or ASN country data mistaken for physical location or ISP service;
- stale or conflicting BGP observations mistaken for current network state;
- duplicate or related sources being counted as independent corroboration;
- source terms or retention rules being interpreted beyond documented evidence;
- historical Git traceability gaps for Phase 1;
- candidate truncation causing incomplete or biased downstream analysis.

### Unresolved questions

- exact NRO report filename, format version, README, and snapshot semantics;
- NRO/RIR license and attribution requirements;
- permitted download, cache, retention, derived, and publication operations;
- whether NRO/RIR should be the first external source;
- institutional or mentor approval requirements;
- exact RDAP source selection and RIPE Terms/AUP treatment;
- exact RIS or RouteViews artifact selection;
- RIPEstat upstream lineage;
- APNIC written determination;
- AFRINIC and LACNIC approval evidence;
- exact package/license requirements for future MRT parsing.

### Proposed academic contribution

The project proposes a compliance-aware, evidence-separated methodology for
location-to-network research. Its contribution is methodological rather than a
claim of verified geographic truth:

- streaming dataset validation without address expansion;
- explicit truncation and candidate completeness metadata;
- family-aware interval comparison;
- separation of allocation, registration, routing, organization, and geography;
- provenance-preserving synthetic evidence models;
- fail-closed permission and source-operation gates;
- categorical confidence and agreement dimensions instead of false numeric
  precision;
- explicit safeguards against physical-location, ownership, and ISP inference.

This approach provides a research template for correlating public datasets
without conflating different evidence roles or overstating their geographic
meaning.

## Final status

**`MENTOR_REVIEW_DOCUMENT_COMPLETE_PHASE_2_NOT_AUTHORIZED`**
