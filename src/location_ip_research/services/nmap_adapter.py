"""Disabled-by-default Nmap availability and target-authorization checks."""

from __future__ import annotations

import ipaddress
import os
import shutil
from pathlib import Path
from typing import Iterable

from location_ip_research.services.adapter_errors import (
    AdapterDisabledError,
    AuthorizationRequiredError,
    InvalidTargetError,
    ToolUnavailableError,
    UnauthorizedTargetError,
)


def _canonical_target(value: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or "%" in value
    ):
        raise InvalidTargetError("Target must be one unpadded IP address")
    try:
        address = ipaddress.ip_address(value)
    except ValueError as error:
        raise InvalidTargetError(
            "Target must be a single IPv4 or IPv6 address, not a range or hostname"
        ) from error
    if address.is_unspecified or address.is_multicast:
        raise InvalidTargetError("Unspecified and multicast targets are not allowed")
    if (
        isinstance(address, ipaddress.IPv4Address)
        and address == ipaddress.IPv4Address("255.255.255.255")
    ):
        raise InvalidTargetError("IPv4 limited broadcast is not allowed")
    return address.compressed


class NmapAdapter:
    """Preflight-only Nmap adapter; no scan execution method is provided."""

    def __init__(
        self,
        *,
        enabled: bool = False,
        executable: str | Path | None = None,
        allowed_targets: Iterable[str] = (),
    ) -> None:
        if not isinstance(enabled, bool):
            raise TypeError("enabled must be a boolean")
        if isinstance(allowed_targets, str):
            raise TypeError("allowed_targets must be a collection of IP addresses")
        self.enabled = enabled
        configured_executable = executable
        if configured_executable is None:
            configured_executable = os.environ.get("NMAP_EXECUTABLE")
        if configured_executable is None:
            installed_executable = Path(
                r"C:\Program Files (x86)\Nmap\nmap.exe"
            )
            if installed_executable.is_file():
                configured_executable = installed_executable
        self.executable_path = self._resolve_executable(configured_executable)
        self.allowed_targets = frozenset(
            _canonical_target(target) for target in allowed_targets
        )

    @staticmethod
    def _resolve_executable(executable: str | Path | None) -> Path | None:
        if executable is None:
            found = shutil.which("nmap") or shutil.which("nmap.exe")
            return Path(found) if found else None

        candidate = Path(executable).expanduser()
        try:
            if candidate.is_file():
                return candidate.resolve(strict=True)
        except (OSError, RuntimeError):
            return None
        found = shutil.which(str(executable))
        return Path(found).resolve() if found else None

    def is_available(self) -> bool:
        return self.executable_path is not None and self.executable_path.is_file()

    def authorize_target(self, target: str, *, authorization_scope: str | None) -> str:
        """Return a canonical allowlisted IP after local preflight checks only."""
        if not self.enabled:
            raise AdapterDisabledError("Nmap adapter is disabled")
        if not self.is_available():
            raise ToolUnavailableError("Nmap executable is unavailable")
        return self.review_target(
            target,
            authorization_scope=authorization_scope,
        )

    def review_target(self, target: str, *, authorization_scope: str | None) -> str:
        """Check scope and exact allowlisting without checking or launching Nmap."""
        if not isinstance(authorization_scope, str) or not authorization_scope.strip():
            raise AuthorizationRequiredError(
                "A documented authorization scope is required"
            )
        canonical_target = _canonical_target(target)
        if canonical_target not in self.allowed_targets:
            raise UnauthorizedTargetError("Target is not in the explicit allowlist")
        return canonical_target
