# Milestone 003 — Phase 1 Implementation-Readiness Report

**Status:** Planning only. Implementation is not authorized. This report
does not approve Phase 1 coding or unblock Phases 2, 3 or 4.

## Scope confirmation

Phase 1 is separately approvable only as offline-only development using
synthetic local fixtures and pure in-memory fakes. It permits no HTTP client,
network transport, source-specific retrieval adapter, external data access,
live RDAP or BGP lookup, external dataset download, or production/source
credential.

APNIC remains `BLOCKED`. Candidate IP addresses must never be connected to,
probed, or scanned. Existing Milestone 001 and 002 behavior must remain
unchanged.

## Exact files proposed for creation

After separate project-owner approval:

- `src/location_ip_research/models/correlation_evidence.py`
- `src/location_ip_research/models/correlation_result.py`
- `src/location_ip_research/services/range_intersection.py`
- `tests/test_correlation_evidence.py`
- `tests/test_correlation_result.py`
- `tests/test_range_intersection.py`
- `tests/fixtures/milestone003_phase1_synthetic.json`

Phase 1 will not create or implement source adapters, HTTP modules, RDAP
modules, BGP modules, credentials, or live transport abstractions.

## Existing files proposed for reuse

- `src/location_ip_research/models/discovery_result.py`
  - Read-only `CandidateAssociation` and `DiscoveryResult` contracts.
- `src/location_ip_research/services/ip_range_processor.py`
  - Reuse `validate_ip_range`; do not duplicate or alter it.
- `src/location_ip_research/services/discovery_engine.py`
  - Read-only input metadata and truncation reference.
- `tests/test_ip_range_processor.py`
- `tests/test_discovery_engine.py`

Existing dataset, geographic matching, distance, SpiderFoot, and
Milestone 001/002 files remain unchanged.

## Data models and fields

### `EvidenceEnvelope`

- `evidence_id`, `evidence_type`, `source_name`
- `source_record_reference`, `source_url`
- `retrieved_at_utc`, `observed_at_utc`
- `valid_from_utc`, `valid_until_utc`, `source_updated_at_utc`
- `verification_status`, `freshness_status`
- `source_snapshot_id`, `source_lineage`, `independence_group`
- `terms_status`, `source_permission_status`
- `attribution`, `limitations`, `raw_payload_digest`

The envelope carries provenance. It does not evaluate source independence,
freshness policy, confidence, or source authority.

### `IPRange`

- `address_family`: `4 | 6`
- `start_text`, `end_text`
- `start_integer`, `end_integer`

The integer endpoints support comparisons only; the implementation must not
expand addresses.

### `GeographicCandidateReference`

- `candidate_ref`, `search_id`, `original_candidate`
- `input_candidate_set_complete`
- `source_total_candidate_count`
- `source_returned_candidate_count`
- `source_candidates_truncated`

### Evidence structures

Phase 1 will define allocation, registration, ASN, BGP observation, and
operator-context structures from the existing data-model specification. It
will preserve synthetic observations and conflicts separately. It will not
implement an evidence evaluator, confidence scoring, source-independence
scoring, source-authority selection, corroboration counting, or winner
selection.

### `RangeMatchRecord`

- Candidate range
- Evidence range or prefix
- Relation
- Inclusive intersection start/end
- Observation or snapshot reference
- Source evidence IDs
- Covered fraction: not calculated

### `CorrelationResult`

- Correlation ID and creation time
- Geographic candidate reference
- Input completeness
- Evidence collections
- Range match records
- Status, missing-evidence, conflict, and limitation metadata

## Range-intersection algorithm

1. Validate candidate endpoints through the existing `validate_ip_range`.
2. Convert the evidence prefix using
   `ipaddress.ip_network(original_text, strict=True)`.
3. Reject noncanonical CIDR input rather than silently normalizing it.
   Preserve the original text for diagnostics.
4. Reject reversed or mixed-family candidate ranges.
5. Convert validated ranges and canonical prefixes to integer bounds.
6. Emit overlap only if `candidate_start <= evidence_end` and
   `evidence_start <= candidate_end`.
7. Compute `intersection_start = max(...)` and
   `intersection_end = min(...)`.
8. Never expand ranges into IPv4 or IPv6 address lists.

### Strict CIDR examples

Valid:

- `192.0.2.0/24`
- `2001:db8:1200::/48`
- `2001:db8:1200:1::/64`

Rejected:

- `192.0.2.1/24`
- `2001:db8:1200:1::1/64`

### Relationship classifications

Every overlapping pair must receive exactly one of:

- `EXACT_PREFIX_MATCH`: the candidate and evidence are the same canonical
  CIDR network and prefix length.
- `EXACT_RANGE_MATCH`: both sides have the same integer bounds but do not
  represent the same exact CIDR prefix.
- `PREFIX_CONTAINS_CANDIDATE`: the evidence prefix contains the complete
  candidate range and is not an exact match.
- `CANDIDATE_CONTAINS_PREFIX`: the candidate range contains the complete
  evidence prefix and is not an exact match.
- `PARTIAL_RANGE_INTERSECTION`: only part of the two intervals overlap.

Non-overlapping pairs are no-match; they do not receive a relation. Preserve
all observations, including adjacent, less-specific, more-specific,
and multi-origin matches.

## Synthetic IPv4 and IPv6 scenarios

### IPv4

- Candidate `198.51.100.10-198.51.100.200`.
- `198.51.100.0/24` covers the candidate with a partial-range relation.
- `198.51.100.64/26` intersects `.64-.127`.
- `198.51.100.192/27` intersects `.192-.200`.
- More-specific prefixes with synthetic MOAS origin sets remain separate.
- Boundary equality matches; adjacency does not.
- Mixed families, invalid addresses, reversed endpoints, and noncanonical CIDR
  inputs are rejected.

### IPv6

Use valid full endpoints, for example:

- Candidate `2001:db8:1200:0::10-2001:db8:1200:2:ffff:ffff:ffff:fffe`
- Less-specific `2001:db8:1200::/48`
- More-specific `2001:db8:1200:1::/64`
- More-specific `2001:db8:1200:2::/64`

The `/48` and `/64` prefixes remain separate synthetic observations. Test
full-width ranges only through integer endpoints and do not enumerate
addresses. Add boundary-equal, reversed, malformed, mixed-family, and
noncanonical CIDR cases.

## Timestamp handling and validation

Implement timezone-aware parsing for synthetic values. Validation scenarios:

- Timezone-aware ISO 8601 timestamps parse and normalize to UTC.
- `Z` and explicit UTC offsets equivalent to UTC compare equally after
  normalization.
- A naive timestamp is rejected, not silently assigned UTC.
- Invalid strings, date-only strings, and out-of-range values are rejected.
- Missing `observed_at_utc` remains unknown/null.
- Missing source precision remains unknown; it is never inferred.
- Retrieval time differs from observation time and must remain in separate
  fields.
- Source text and precision are preserved even when normalized UTC values are
  used for comparison.
- Two retrieval timestamps for the same synthetic event do not change the
  source observation time.

No freshness or confidence state is derived by Phase 1.

## Evidence observation separation

Synthetic observations with the same prefix remain separate when:

- Collector differs.
- Observation time differs.
- Source, peer, or source record reference differs.
- Event type differs, such as RIB, announcement, or withdrawal.

Identical observations are not merged merely for sharing a prefix or origin
set. Withdrawal remains an event; it does not produce an inferred current route
state.

## Truncation and incomplete input

When `candidates_truncated` is true:

- Set `input_candidate_set_complete=false`.
- Preserve total and returned candidate counts.
- Process only retained candidates.
- Mark `INPUT_CANDIDATE_SET_TRUNCATED`.
- Never infer omitted evidence or complete geographic coverage.

## Regression-test plan

Phase 1 tests run locally and only use synthetic fixtures.

Required existing coverage:

- `tests/test_ip_range_processor.py`
- `tests/test_discovery_engine.py`
- Candidate-limit and truncation assertions
- All existing Milestone 001 and 002 test discovery

No passing regression result is claimed until the suite is independently run
after implementation approval.

## Security and scope controls

- No HTTP, sockets, subprocess network calls, or network imports.
- No external source access or dataset retrieval.
- No source-adapter implementation or contract tests.
- No credentials or secret configuration.
- No candidate-IP connection, probing, or scanning.
- No DB-IP or SpiderFoot file changes.
- No confidence percentages or physical-location claims.
- No source authority or source-independence inference.
- No live integration in tests or examples.

## Acceptance criteria

- Family-safe IPv4/IPv6 behavior.
- Strict, canonical CIDR validation.
- Correct inclusive intersections and all five classifications.
- Large ranges remain integer-only.
- Synthetic observations preserve collector and observation-time identity.
- Timestamp handling covers all specified cases.
- Truncation cannot be represented as complete input.
- Missing, redacted, invalid, and error evidence remain distinct.
- Milestone 001 and 002 behavior remains unchanged.
- No live source or external fixture dependency exists.

## Explicit non-goals

- Source adapters or live RDAP/BGP integration.
- External snapshots or dataset downloads.
- Evidence evaluation or confidence scoring.
- Source-independence scoring or corroboration counting.
- Authoritative-source selection or winner selection.
- Delegated statistics, PeeringDB, CAIDA, or RIPEstat implementation.
- SpiderFoot, dashboard, or API integration.
- Physical-location validation or full coverage claims.
- Phase 2, 3 or 4 implementation or authorization.
