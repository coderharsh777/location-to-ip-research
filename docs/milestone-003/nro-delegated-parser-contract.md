# Milestone 003 — NRO/RIR Delegated Statistics Parser Contract

**Status:** `PARSER_CONTRACT_DESIGN_COMPLETE_IMPLEMENTATION_NOT_AUTHORIZED`

**NRO permission status:** `PENDING_CLARIFICATION`

**APNIC permission status:** `BLOCKED`

This is a design-only contract for a possible future parser. It does not
authorize report retrieval, implementation, live parsing, data storage,
geographic correlation, or publication.

## 1. Purpose and scope

This document defines the future input, normalization, validation, provenance,
and failure contracts for an NRO/RIR delegated-statistics snapshot parser.

The contract applies to a future delegated-stats snapshot adapter described in
the project architecture and implementation plan. It does not specify or
implement executable code. Synthetic examples in this document are fictional
and are not evidence of a real report format or real network allocation.

The parser must remain disabled unless the exact report artifact and all
required operations receive explicit source approval. A delegated-statistics
record is allocation evidence only. It must not be normalized into a routing,
physical-location, current-use, or retail-ISP assertion.

## 2. Input format assumptions

### 2.1 Verified facts from existing project documents

The following facts are documented in the existing project evidence:

- NRO describes an extended delegated report covering IPv4 ranges, IPv6 ranges,
  and ASNs.
- Existing project documentation describes the report as updated daily.
- The report is a dated snapshot, not a live routing or registration source.
- The project requires preserving registry, resource type, country code,
  start, size, status, date, snapshot identity, and row reference.
- The normalized data model must keep IPv4 and IPv6 distinct and use inclusive
  integer ranges.
- The project must preserve original source text and provenance.
- The source matrix currently records NRO/RIR statistics as
  `PENDING_CLARIFICATION`.
- APNIC is `BLOCKED`, and AFRINIC and LACNIC are `NOT_REVIEWED`.

### 2.2 Unverified report-format assumptions

The exact official report structure is not verified by this contract. In
particular, the following remain unknown:

- exact report filename and official download location;
- report version/header spelling;
- field delimiter and quoting rules;
- whether all fields are pipe-, tab-, or otherwise delimited;
- exact field column positions;
- exact status value vocabulary;
- exact date format;
- IPv6 size semantics;
- ASN quantity representation;
- ASCII, comment, footer, summary, or checksum conventions;
- opaque-id semantics;
- snapshot or publication date semantics.

These items must not be inferred from a known public delegated-statistics
format alone. The future implementation must consume only a format definition
that has been reviewed and approved as matching the exact selected artifact.

### 2.3 Official README/report evidence required

Before implementation, a future reviewer must obtain and record the exact
official report README/header documentation and the selected report version.
Evidence must establish:

- header and report version;
- file encoding and line format;
- exact delimiter, escaping, and comment conventions;
- all field names and positions;
- IPv4 start/size interpretation;
- IPv6 start/prefix or size interpretation;
- ASN start/quantity interpretation;
- status and date vocabularies;
- registry identifier vocabulary;
- country-code rules;
- summary or total-line behavior;
- snapshot/publication date semantics;
- license, attribution, and redistribution requirements.

No parser behavior may depend on undocumented column positions or status
aliases.

## 3. Normalized record contract

Every valid allocation record must normalize to an `AllocationRecord` and retain
a shared evidence envelope.

### Shared fields

| Field | Required type | Contract |
|---|---|---|
| `registry` | string | Registry identifier exactly as reported; no inferred country or owner mapping |
| `country_code_as_reported` | string or `unknown` | Preserve exactly; do not infer location |
| `resource_type` | enum | `ipv4`, `ipv6`, or `asn` |
| `range_or_asn` | structured value | IPv4/IPv6 inclusive range or ASN start/end quantity according to confirmed format |
| `allocation_status` | enum or `unknown` | Preserve original then normalize only with verified semantics |
| `allocation_date` | date or `unknown` | Source allocation/delegation date, not retrieval or snapshot date |
| `source_snapshot_id` | string | Exact artifact identity; must not be guessed |
| `source_row_reference` | string | Physical or logical row reference sufficient to re-open the source row |
| `evidence_envelope` | object | Source, snapshot, provenance, terms, verification, and limitations metadata |
| `source_raw_values` | structured snapshot | Original fields needed for replay, bounded by approved storage scope |

### 3.1 IPv4 allocation/delegation

Required normalized fields:

- `registry`;
- `resource_type = ipv4`;
- `start_address_text`;
- `inclusive_start_integer`;
- `inclusive_end_integer`;
- `address_count_or_size` only if the confirmed official format uses a size;
- `allocation_status`;
- `allocation_date`;
- `country_code_as_reported`;
- `source_snapshot_id`;
- `source_row_reference`;
- evidence provenance.

IPv4 start and size semantics must come from the exact verified format. The
parser must not silently convert CIDR notation, host addresses, or network
prefixes unless the official format documents that conversion.

### 3.2 IPv6 allocation/delegation

Required normalized fields:

- `registry`;
- `resource_type = ipv6`;
- `start_address_text`;
- `inclusive_start_integer`;
- `inclusive_end_integer`;
- `prefix_size_or_address_quantity` only if present and semantically confirmed;
- `allocation_status`;
- `allocation_date`;
- `country_code_as_reported`;
- `source_snapshot_id`;
- `source_row_reference`;
- evidence provenance.

IPv6 prefix-size interpretation is permitted only after the exact official
README/report confirms it. The parser must not assume a conventional prefix
rule where the official format instead means an address quantity or another
encoding.

### 3.3 ASN allocation/delegation

Required normalized fields:

- `registry`;
- `resource_type = asn`;
- `start_asn`;
- `asn_quantity`, only if the verified format supplies it;
- `end_asn`, only if derived or supplied under confirmed format semantics;
- `allocation_status`;
- `allocation_date`;
- `country_code_as_reported`;
- `source_snapshot_id`;
- `source_row_reference`;
- evidence provenance.

A single ASN record must store a positive integer start value. A quantity or
range is valid only when the exact format explains how it is encoded.

## 4. IPv4 and IPv6 normalization

### 4.1 Inclusive integer ranges

The normalized range must be:

```text
address_family
original_start_text
start_integer
end_integer
original_end_or_size_text, if present
```

The range is inclusive. Endpoints remain textual where the source supplies
them. Integer values are used only for family-aware interval comparison.

### 4.2 Address-family and boundary validation

The parser must:

- validate start values using the appropriate IPv4 or IPv6 parser;
- reject any IPv4 value under an IPv6 contract or vice versa;
- reject reversed ranges;
- reject mixed-family ranges;
- reject values outside the IPv4 or IPv6 address-width bounds;
- reject malformed, ambiguous, or padded encodings when the official format
  requires canonical values;
- preserve original text and validation reasons.

Canonicalization is not implicit range correction. IPv4 leading-zero or
noncanonical IPv6 forms must be handled according to the confirmed format, not
silently rewritten unless the format explicitly permits it.

### 4.3 IPv6 prefix-size interpretation

Before implementation, the exact official format must explicitly establish
whether an IPv6 size represents:

- a prefix length;
- a count of addresses;
- another unit; or
- a range quantity with another documented formula.

If semantics are not established, the row must be quarantined as unknown format
or ambiguous range. The parser must not invent an end address.

### 4.4 No enumeration or implicit correction

The parser must:

- never expand an allocation to individual addresses;
- never enumerate an IPv6 or large IPv4 interval;
- calculate end boundaries using integer arithmetic only;
- not clamp a start, end, or size to an address-width boundary;
- not infer a missing end or prefix from neighboring rows;
- not repair a noncanonical input unless this behavior is explicitly approved
  in the format contract.

## 5. ASN normalization

### 5.1 Positive integer validation

An ASN value must:

- contain only the confirmed source representation after format validation;
- parse as a positive integer;
- not accept zero, negative values, signs, decimals, or range notation unless
  the confirmed format explicitly permits and defines it;
- preserve the original representation.

The project should not treat a source `AS0`-style representation as an integer
until the exact format and semantics are confirmed.

### 5.2 Start ASN and quantity validation

The parser must validate:

- start ASN is within the documented ASN range;
- quantity is present and positive if required by the confirmed format;
- quantity multiplication cannot overflow an implementation-safe integer bound;
- derived end ASN is not outside a permitted source range.

ASN start and quantity semantics must be confirmed by the official README.
The parser must not assume that an ASN field is always a single integer or
that a quantity is always a count.

### 5.3 End ASN derivation

End ASN derivation is permitted only when the confirmed format says quantity
means:

```text
end_asn = start_asn + quantity - 1
```

If the report supplies an end ASN directly, it must be retained as reported
and validated against the source format. A derived end and a conflicting
supplied end must create a conflicting or ambiguous result, not a silent
winner.

### 5.4 Invalid and ambiguous ASN records

The following must be rejected or quarantined:

- missing or nonnumeric start;
- zero or negative quantity;
- invalid end;
- contradictory start/end/quantity;
- overflow;
- format-specific reserved or unknown values that cannot be interpreted
  safely.

## 6. Status and date handling

### 6.1 Original values

The parser must preserve:

- original status text;
- original allocation/date text;
- source snapshot/publication date text;
- source update or report metadata text, if provided;
- original row reference.

### 6.2 Verified normalization

Normalization from an original status to `allocated`, `assigned`, `reserved`,
`available`, `other`, or `unknown` is allowed only under a mapping verified
against the exact report documentation. Undocumented aliases must remain
`unknown` or `other`, with an error reason.

An unknown status is not an invalid status unless the source format says the
value is malformed. It must remain a separately represented value and must
not imply free, available, assigned, or unallocated state.

### 6.3 Invalid dates

The parser must distinguish:

- valid allocation date;
- missing allocation date;
- malformed allocation date;
- ambiguous or timezone-less date;
- valid snapshot date;
- missing snapshot date.

Timezone semantics must not be invented for an allocation date. If a date-only
value is not a timestamp, it must remain date-only and must not be converted
to a UTC timestamp.

### 6.4 Three time concepts

| Time concept | Meaning |
|---|---|
| `allocation_date` | Date represented by the source allocation row |
| `snapshot_date` | Publication or snapshot date supplied by the artifact |
| `retrieved_at_utc` | Future client retrieval time, only after authorization |

Retrieval time must never substitute for allocation date or snapshot date.
Missing source dates must not be filled with the workstation date, report
retrieval date, or current date.

## 7. Validation and error model

The parser contract must emit append-only results rather than silently discard
input. An outcome must include row reference, outcome type, reason, original
fields, and enough provenance to distinguish parse failure from data semantics.

| Outcome | Meaning | Required behavior |
|---|---|---|
| `VALID_ROW` | All required fields and safe interpretation are established | Create an allocation record and retain provenance |
| `MALFORMED_ROW` | Line/field structure cannot be parsed | Quarantine; preserve raw row reference and reason |
| `MISSING_REQUIRED_FIELD` | A required format field is absent | Quarantine; identify each missing field |
| `INVALID_IP_ADDRESS` | IP start/end cannot be parsed | Quarantine; preserve original text |
| `MIXED_ADDRESS_FAMILY` | IPv4 and IPv6 values are combined in one range | Quarantine; never normalize family |
| `INVALID_RANGE_OR_SIZE` | Range, size, start, or boundary is unsafe or contradictory | Quarantine; preserve source values and reason |
| `INVALID_ASN` | ASN start, quantity, or end is invalid | Quarantine; identify each failing field |
| `UNKNOWN_STATUS` | Status is absent or not mapped by verified semantics | Preserve value as unknown; do not infer availability |
| `INVALID_DATE` | Allocation or snapshot date cannot be safely interpreted | Quarantine if date is required; record separate source date states |
| `DUPLICATE_ROW` | Semantically identical row appears more than once | Retain both source references or a deduplicated view with provenance |
| `CONFLICTING_ROW` | Same resource/snapshot has differing semantic fields | Retain both records and emit conflict; do not choose a winner |
| `UNKNOWN_FORMAT_VERSION` | Artifact/header format is unrecognized | Stop parsing; no partial best-effort normalization |
| `MISSING_SNAPSHOT_METADATA` | Artifact identity or snapshot date is unavailable | Fail closed or quarantine snapshot-dependent records |

Malformed and invalid records must be reported with the exact row reference,
format version, and reason code. Valid rows must not mask invalid rows.

### Duplicate and conflict definitions

A duplicate requires matching confirmed semantic key fields and original
snapshot provenance. A conflict requires overlapping or equal resource scope
but different source fields such as status or allocation date.

Source lineages and row references must remain visible in both cases. Duplicate
records must not increase evidence quality or independent corroboration.

## 8. APNIC exclusion

The APNIC exclusion is fail closed.

- APNIC remains `BLOCKED`.
- APNIC records must not enter geographic-correlation processing.
- APNIC records must not be converted into a permitted fallback registry record.
- An aggregate report containing APNIC rows must not bypass the row-level
  block.
- Processing or storing APNIC records is prohibited under this task.
- No APNIC endpoint, mirror, row, or aggregate report may be accessed in this
  design task.

Future processing must reject or isolate APNIC rows before range
normalization and before evidence correlation. A report-wide processor must not
silently skip APNIC rows and then treat the remaining report as complete for
APNIC-covered ranges. The result must expose
`SOURCE_APNIC_EXCLUDED` or an equivalent explicit outcome and must not imply
universal RIR coverage.

If an exact registry identifier is unknown or ambiguous, the parser must
quarantine the row rather than infer that it is permitted or is not APNIC.

## 9. Provenance and snapshot identity

Every normalized record must carry:

- exact source name;
- exact artifact filename;
- report version/header, when available;
- snapshot/publication date;
- source row reference;
- retrieval timestamp, only after future authorization;
- attribution text or reference;
- permission record reference;
- source permission status;
- verification status;
- limitations.

The evidence envelope must follow the existing shared data-model fields, including
`evidence_id`, `source_name`, `source_record_reference`, `source_url`,
`source_snapshot_id`, `terms_status`, `source_permission_status`,
`attribution`, `limitations`, and `raw_payload_digest` only if a digest is
obtained under future approval.

This contract must not claim that a digest or snapshot identity exists before
the exact artifact is obtained and verified.

## 10. Synthetic test scenarios

The following scenarios are descriptions only; no test files are created by
this task.

### Valid IPv4 row

Use entirely fictional IPv4 values and a fictional registry identifier. The
result must create an inclusive integer range, preserve original text, validate
family and bounds, and record the fictional snapshot and row reference.

### Valid IPv6 row

Use entirely fictional IPv6 values and a size encoding accepted only by the
confirmed fictional contract. The result must create an inclusive integer range
without enumeration and preserve prefix-size semantics from the format.

### Valid ASN row

Use entirely fictional positive start and quantity values. The result must
derive or supply an end ASN only under the confirmed format rule and preserve
the original values.

### Invalid range

Include contradictory start/end or size values. The result must be quarantined
with `INVALID_RANGE_OR_SIZE` and the source row reference.

### Invalid date

Include a malformed allocation date. The result must distinguish malformed
source date from missing snapshot/retrieval metadata and must not substitute
workstation time.

### Unknown status

Include an unrecognized fictional status. The result must preserve it and emit
`UNKNOWN_STATUS`; it must not infer allocation availability.

### Duplicate row

Include identical fictional semantic rows under two row references. The result
must preserve both references and not increase corroboration.

### Conflicting row

Include two fictional rows with equal resource scope but conflicting status or
date. The result must preserve both and emit a conflict outcome.

### APNIC exclusion

Include a fictional APNIC registry identifier. The result must fail closed,
exclude the row from correlation, and preserve an explicit exclusion outcome.

### Missing snapshot metadata

Include a fictional valid row without filename, report version, or snapshot
identity. The result must be quarantined or stop the snapshot operation.

### Unknown format/version

Include a fictional unrecognized header. The parser must emit
`UNKNOWN_FORMAT_VERSION` and must not partially parse rows.

## 11. Security and failure behavior

### Source permission absent

The parser must disable the adapter when permission status is not
`APPROVED` or `APPROVED_WITH_LIMITS` for the exact operation. No retrieval,
transient processing, storage, derivation, or publication fallback is allowed.

### Report format unknown

The parser must not use heuristics or guessed delimiters to create
allocation evidence. It must emit `UNKNOWN_FORMAT_VERSION` and stop.

### Snapshot identity missing

The parser must reject snapshot-dependent records or attach
`MISSING_SNAPSHOT_METADATA` and fail closed. A filename or retrieval date
cannot substitute for artifact identity.

### APNIC records encountered

The parser must isolate or reject APNIC rows before normalization/correlation.
The aggregate report must remain marked partial for blocked registry scope.

### Required provenance absent

The parser must not emit a source-ready allocation record. It must quarantine
the row and list missing provenance fields.

### Unsafe interpretation

Any ambiguity in address-family, range size, ASN quantity, status, date, or
format must produce an explicit validation error or quarantine outcome. The
parser must not choose a likely interpretation.

The overall failure policy is fail closed. If one required interpretation
cannot be established safely, no downstream geographic, routing, ISP, or
confidence conclusion may be inferred from that record.

## 12. Implementation readiness checklist

Before future implementation begins, all of the following must be satisfied:

- [ ] NRO/RIR source permission is changed only through the existing approval
  process and evidence is documented.
- [ ] A written or documented operation-level approval covers:
  - exact report retrieval/download;
  - allowed query or download volume/rate;
  - in-memory/transient processing;
  - raw and normalized persistent storage;
  - cache and snapshot retention;
  - audit log retention;
  - derived geographic-correlation analysis;
  - publication and redistribution.
- [ ] The approval record identifies decision owner, evidence, review date,
  restrictions, next-review date if applicable, terms/README version, and
  attribution requirements.
- [ ] The exact official report filename and official README/header are selected
  and recorded.
- [ ] Report version, encoding, field positions/delimiters, and status/date
  vocabularies are reviewed.
- [ ] IPv4 size semantics are confirmed.
- [ ] IPv6 prefix-size or quantity semantics are confirmed.
- [ ] ASN start/quantity semantics are confirmed.
- [ ] Snapshot/publication date semantics are confirmed.
- [ ] Snapshot identity and digest policy are confirmed.
- [ ] APNIC remains BLOCKED and aggregate-report filtering is approved.
- [ ] AFRINIC and LACNIC remain `NOT_REVIEWED` until separately handled.
- [ ] Persistent retention and purge policies are documented.
- [ ] Attribution and publication wording are human reviewed.
- [ ] Synthetic parser tests are authorized and source-independent.
- [ ] Source-adapter tests use approved fixtures or licensed/permission-cleared
  recorded artifacts only.
- [ ] The project owner separately approves Phase 2 implementation.
- [ ] Existing Milestone 001 and 002 behavior remains unchanged.

Completion of this parser-contract design checklist does not itself grant
approval.

## 13. Final status

`PARSER_CONTRACT_DESIGN_COMPLETE_IMPLEMENTATION_NOT_AUTHORIZED`
