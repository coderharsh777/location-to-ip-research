# Milestone 003 — BGP Prefix Intersection Specification

**Status:** Design only; no route retrieval or implementation authorized.

## Purpose and semantics

For each geographic candidate's inclusive IP range, preserve every BGP route
prefix that overlaps it for the selected observation source, collector, and
time scope. A matching prefix is evidence that the specified source observed
that route; it is not proof that one ASN owns, operates, or serves every IP in
the candidate range.

Keep the candidate's `CANDIDATE_GEOGRAPHIC_ASSOCIATION` evidence distinct
from route evidence. Record the route prefix, all origin ASNs, source and
collector, peer when available, event/RIB timestamp, retrieval timestamp,
and any conflict or completeness limitation.

## Matching rules

1. Parse candidate endpoints as an inclusive range and route evidence as a
   CIDR prefix using `ipaddress.ip_network(value, strict=True)` for
   synthetic/evidence fixtures. Reject noncanonical CIDR input rather than
   silently normalizing it, and preserve original input text. Require the same
   address family.
2. Convert each to integer interval bounds without expanding addresses.
3. Emit a match when:

   ```text
   candidate_start <= prefix_end
   and prefix_start <= candidate_end
   ```

4. Compute and retain the exact inclusive intersection:

   ```text
   intersection_start = max(candidate_start, prefix_start)
   intersection_end   = min(candidate_end, prefix_end)
   ```

5. Preserve every distinct intersecting prefix, including overlapping
   less-specific and more-specific routes. Do not discard a less-specific
   route simply because a more-specific route also intersects.
6. Classify `EXACT_PREFIX_MATCH` only when the candidate itself is exactly
   the same CIDR network and prefix length as the route. An arbitrary range
   equal in bounds may be labeled `EXACT_RANGE_MATCH`, but is not a prefix
   match unless represented as that CIDR.
7. Classify other relations as `PREFIX_CONTAINS_CANDIDATE`,
   `CANDIDATE_CONTAINS_PREFIX`, or `PARTIAL_RANGE_INTERSECTION`.
8. For each observation, retain every origin ASN. Multiple origins for the
   same prefix/time/source are `MOAS`; do not select a winner.
9. Keep observations from different times, collectors, peers, and sources
   separate. If comparable records conflict, emit `CONFLICTING_OBSERVATIONS`
   with all contributing evidence IDs and explain scope/time differences.
10. Preserve withdrawals as events. A withdrawal is not a route observation
   at an unspecified later time unless a time-aligned state reconstruction
   supports that conclusion.

Longest-prefix matching is address-specific. If determining effective
per-address route state, require a complete, time-aligned collector RIB and
continuous updates with withdrawals applied. Otherwise report intersecting
prefix observations, not a single “winning” origin across the candidate.

## Worked IPv4 example

Candidate interval:

```text
198.51.100.10 – 198.51.100.200
```

Illustrative observations from one collector at a stated time:

| Prefix | Origin ASNs | Intersection with candidate | Interpretation |
|---|---|---|---|
| `198.51.100.0/24` | `AS64510` | `.10 – .200` | Less-specific route covers the candidate interval |
| `198.51.100.64/26` | `AS64520`, `AS64521` | `.64 – .127` | More-specific partial intersection with MOAS |
| `198.51.100.192/27` | `AS64530` | `.192 – .200` | More-specific partial intersection |

The output preserves all three prefix observations and their origin sets.
It must not claim AS64510 serves the entire candidate: more-specific
observations overlap subranges, and the collector's view is not universal.
The exact intersections are scoped to that collector and observation time.

## Worked IPv6 example

Candidate interval:

```text
2001:db8:1200:0::10 – 2001:db8:1200:2:ffff:ffff:ffff:fffe
```

Illustrative observations from one collector:

| Prefix | Origin ASNs | Intersection | Interpretation |
|---|---|---|---|
| `2001:db8:1200::/48` | `AS64540` | Entire candidate interval | Less-specific covering route |
| `2001:db8:1200:1::/64` | `AS64541` | Candidate portion inside that `/64` | More-specific partial intersection |
| `2001:db8:1200:2::/64` | `AS64542`, `AS64543` | Candidate portion inside that `/64` | More-specific partial intersection with MOAS |

This example demonstrates interval logic only; `2001:db8::/32` is reserved
for documentation and is not a production route claim. Preserve each
intersection independently and do not assign any one origin to the full
candidate range.

## Missing and conflicting evidence

- No matching record means only “not observed in the retrieved source,
  collector, and time scope.” It is not proof that no route exists.
- Different origins for the same prefix at different times are temporal
  changes unless time-aligned evidence establishes a conflict.
- Different origins for the same prefix in the same relevant view are
  retained as multiple origins.
- Conflicting source observations remain separately attributable. Do not
  choose a preferred origin without an explicit, reviewed rule.
- Route origin is not registration ownership, subscriber service, or physical
  location evidence.
