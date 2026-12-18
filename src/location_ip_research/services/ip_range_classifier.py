"""Read-only IPv4/IPv6 range classification using a pinned IANA snapshot."""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass

Address = ipaddress.IPv4Address | ipaddress.IPv6Address
Network = ipaddress.IPv4Network | ipaddress.IPv6Network
IPV4_REGISTRY_UPDATED = "2026-12-08"
IPV6_REGISTRY_UPDATED = "2025-10-09"
REGISTRY_VERSION = (
    f"IANA IPv4 {IPV4_REGISTRY_UPDATED}; IPv6 {IPV6_REGISTRY_UPDATED}"
)
REGISTRY_SOURCES = (
    "https://www.iana.org/assignments/iana-ipv4-special-registry/",
    "https://www.iana.org/assignments/iana-ipv6-special-registry/",
)


@dataclass(frozen=True)
class _AddressRule:
    network: Network
    name: str
    category: str
    special_purpose: bool
    globally_reachable: bool | None


def _rule(
    network: str,
    name: str,
    category: str,
    globally_reachable: bool | None,
    *,
    special_purpose: bool = True,
) -> _AddressRule:
    return _AddressRule(
        network=ipaddress.ip_network(network),
        name=name,
        category=category,
        special_purpose=special_purpose,
        globally_reachable=globally_reachable,
    )


# IANA registry entries are pinned to their published update dates above.
_RULES = (
    _rule("0.0.0.0/8", "This network", "reserved", False),
    _rule("0.0.0.0/32", "This host on this network", "unspecified", False),
    _rule("10.0.0.0/8", "Private-Use", "private", False),
    _rule("100.64.0.0/10", "Shared Address Space", "special_purpose", False),
    _rule("127.0.0.0/8", "Loopback", "loopback", False),
    _rule("169.254.0.0/16", "Link Local", "link_local", False),
    _rule("172.16.0.0/12", "Private-Use", "private", False),
    _rule("192.0.0.0/24", "IETF Protocol Assignments", "special_purpose", False),
    _rule("192.0.0.0/29", "IPv4 Service Continuity Prefix", "special_purpose", False),
    _rule("192.0.0.8/32", "IPv4 dummy address", "special_purpose", False),
    _rule("192.0.0.9/32", "Port Control Protocol Anycast", "special_purpose", True),
    _rule(
        "192.0.0.10/32",
        "Traversal Using Relays around NAT Anycast",
        "special_purpose",
        True,
    ),
    _rule("192.0.0.170/32", "NAT64/DNS64 Discovery", "special_purpose", False),
    _rule("192.0.0.171/32", "NAT64/DNS64 Discovery", "special_purpose", False),
    _rule("192.0.2.0/24", "Documentation (TEST-NET-1)", "special_purpose", False),
    _rule("192.31.196.0/24", "AS112-v4", "special_purpose", True),
    _rule("192.52.193.0/24", "AMT", "special_purpose", True),
    _rule("192.88.99.0/24", "Deprecated 6to4 Relay Anycast", "special_purpose", None),
    _rule("192.88.99.2/32", "6a44-relay anycast address", "special_purpose", False),
    _rule("192.168.0.0/16", "Private-Use", "private", False),
    _rule("192.175.48.0/24", "Direct Delegation AS112 Service", "special_purpose", True),
    _rule("198.18.0.0/15", "Benchmarking", "special_purpose", False),
    _rule("198.51.100.0/24", "Documentation (TEST-NET-2)", "special_purpose", False),
    _rule("203.0.113.0/24", "Documentation (TEST-NET-3)", "special_purpose", False),
    _rule("224.0.0.0/4", "Multicast", "multicast", False, special_purpose=False),
    _rule("240.0.0.0/4", "Reserved", "reserved", False),
    _rule("255.255.255.255/32", "Limited Broadcast", "reserved", False),
    _rule("::/128", "Unspecified Address", "unspecified", False),
    _rule("::1/128", "Loopback Address", "loopback", False),
    _rule("::ffff:0:0/96", "IPv4-mapped Address", "special_purpose", False),
    _rule("64:ff9b::/96", "IPv4-IPv6 Translation", "special_purpose", True),
    _rule("64:ff9b:1::/48", "IPv4-IPv6 Translation", "special_purpose", False),
    _rule("100::/64", "Discard-Only Address Block", "special_purpose", False),
    _rule("100:0:0:1::/64", "Dummy IPv6 Prefix", "special_purpose", False),
    _rule("2001::/23", "IETF Protocol Assignments", "special_purpose", False),
    _rule("2001::/32", "TEREDO", "special_purpose", None),
    _rule("2001:1::1/128", "Port Control Protocol Anycast", "special_purpose", True),
    _rule(
        "2001:1::2/128",
        "Traversal Using Relays around NAT Anycast",
        "special_purpose",
        True,
    ),
    _rule(
        "2001:1::3/128",
        "DNS-SD Service Registration Protocol Anycast",
        "special_purpose",
        True,
    ),
    _rule("2001:2::/48", "Benchmarking", "special_purpose", False),
    _rule("2001:3::/32", "AMT", "special_purpose", True),
    _rule("2001:4:112::/48", "AS112-v6", "special_purpose", True),
    _rule("2001:10::/28", "Deprecated ORCHID", "special_purpose", None),
    _rule("2001:20::/28", "ORCHIDv2", "special_purpose", True),
    _rule("2001:30::/28", "Drone Remote ID Protocol Entity Tags", "special_purpose", True),
    _rule("2001:db8::/32", "Documentation", "special_purpose", False),
    _rule("2002::/16", "6to4", "special_purpose", None),
    _rule("2620:4f:8000::/48", "Direct Delegation AS112 Service", "special_purpose", True),
    _rule("3fff::/20", "Documentation", "special_purpose", False),
    _rule("5f00::/16", "Segment Routing (SRv6) SIDs", "special_purpose", False),
    _rule("fc00::/7", "Unique-Local", "private", False),
    _rule("fe80::/10", "Link-Local Unicast", "link_local", False),
    _rule("ff00::/8", "Multicast", "multicast", False, special_purpose=False),
)

_CLASS_ORDER = (
    "global",
    "private",
    "loopback",
    "link_local",
    "multicast",
    "reserved",
    "unspecified",
    "special_purpose",
)


def _parse_address(value: str, field_name: str) -> Address:
    if not isinstance(value, str) or not value or value != value.strip() or "%" in value:
        raise ValueError(f"{field_name} must be an unscoped IP address without whitespace")
    try:
        return ipaddress.ip_address(value)
    except ValueError as error:
        raise ValueError(f"{field_name} is not a valid IPv4 or IPv6 address") from error


def _overlaps(network: Network, start: int, end: int) -> bool:
    return int(network.network_address) <= end and start <= int(network.broadcast_address)


def _most_specific_rule(address: Address) -> _AddressRule | None:
    matching = [
        rule for rule in _RULES
        if rule.network.version == address.version and address in rule.network
    ]
    return max(matching, key=lambda rule: rule.network.prefixlen, default=None)


def _unregistered_address_class(address: Address) -> str:
    if address.is_unspecified:
        return "unspecified"
    if address.is_loopback:
        return "loopback"
    if address.is_link_local:
        return "link_local"
    if address.is_multicast:
        return "multicast"
    if address.is_private:
        return "private"
    if address.is_reserved:
        return "reserved"
    if address.is_global:
        return "global"
    return "special_purpose"


def _rule_class(rule: _AddressRule) -> str:
    if rule.globally_reachable is True:
        return "global"
    return rule.category


def classify_ip_range(ip_start: str, ip_end: str) -> dict:
    """Classify an inclusive IP range without probing it or changing local data."""
    start_address = _parse_address(ip_start, "ip_start")
    end_address = _parse_address(ip_end, "ip_end")
    if start_address.version != end_address.version:
        raise ValueError("ip_start and ip_end must use the same address family")

    start = int(start_address)
    end = int(end_address)
    if start > end:
        raise ValueError("ip_start must not be greater than ip_end")

    family_rules = tuple(
        rule for rule in _RULES if rule.network.version == start_address.version
    )
    overlaps = tuple(
        rule for rule in family_rules
        if rule.special_purpose and _overlaps(rule.network, start, end)
    )
    relevant_rules = tuple(
        rule for rule in family_rules if _overlaps(rule.network, start, end)
    )

    boundaries = {start, end + 1}
    for rule in relevant_rules:
        network_start = int(rule.network.network_address)
        network_end = int(rule.network.broadcast_address)
        boundaries.add(max(start, network_start))
        boundaries.add(min(end + 1, network_end + 1))

    sorted_boundaries = sorted(boundaries)
    classes: set[str] = set()
    has_unknown_global_reachability = False
    for segment_start in sorted_boundaries[:-1]:
        address = ipaddress.ip_address(segment_start)
        rule = _most_specific_rule(address)
        if rule is None:
            classes.add(_unregistered_address_class(address))
        else:
            classes.add(_rule_class(rule))
            if rule.globally_reachable is None:
                has_unknown_global_reachability = True

    ordered_classes = [category for category in _CLASS_ORDER if category in classes]
    classification = (
        ordered_classes[0] if len(ordered_classes) == 1 else "mixed"
    )
    contains_global_addresses = "global" in classes
    globally_routable: bool | None
    if classification == "mixed" or has_unknown_global_reachability:
        globally_routable = None
    else:
        globally_routable = contains_global_addresses

    sorted_overlaps = sorted(
        overlaps,
        key=lambda rule: (
            int(rule.network.network_address),
            -rule.network.prefixlen,
            rule.name,
        ),
    )
    return {
        "ip_start": str(start_address),
        "ip_end": str(end_address),
        "address_family": start_address.version,
        "classification": classification,
        "categories": ordered_classes,
        "start_classification": (
            _rule_class(start_rule)
            if (start_rule := _most_specific_rule(start_address)) is not None
            else _unregistered_address_class(start_address)
        ),
        "end_classification": (
            _rule_class(end_rule)
            if (end_rule := _most_specific_rule(end_address)) is not None
            else _unregistered_address_class(end_address)
        ),
        "globally_routable": globally_routable,
        "contains_globally_routable_addresses": contains_global_addresses,
        "has_special_purpose_overlap": bool(overlaps),
        "special_purpose_overlaps": [
            {
                "network": str(rule.network),
                "name": rule.name,
                "globally_reachable": rule.globally_reachable,
            }
            for rule in sorted_overlaps
        ],
        "registry_version": REGISTRY_VERSION,
        "registry_sources": list(REGISTRY_SOURCES),
        "authorization_to_scan": "not_assessed",
        "limitations": [
            "Global routability does not prove actual reachability or permission to scan.",
            "This read-only classification does not authorize or initiate network activity.",
        ],
    }
