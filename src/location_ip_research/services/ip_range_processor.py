"""Address-family-aware IP range validation without address expansion."""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass


@dataclass(frozen=True)
class ValidatedIPRange:
    original_start: str
    original_end: str
    address_family: int


def validate_ip_range(start_text: str, end_text: str) -> ValidatedIPRange:
    try:
        start = ipaddress.ip_address(start_text.strip())
        end = ipaddress.ip_address(end_text.strip())
    except ValueError as error:
        raise ValueError("IP range contains an invalid address") from error

    if start.version != end.version:
        raise ValueError("IP range endpoints must use the same address family")
    if int(start) > int(end):
        raise ValueError("IP range start must not be greater than its end")

    return ValidatedIPRange(
        original_start=start_text,
        original_end=end_text,
        address_family=start.version,
    )
