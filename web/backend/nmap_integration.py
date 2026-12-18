"""Nmap subprocess integration for manually initiated, allowlisted scans."""

import ipaddress
import os
import subprocess
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any

from location_ip_research.services.adapter_errors import (
    AdapterDisabledError,
    AuthorizationRequiredError,
    InvalidTargetError,
    ToolExecutionError,
    ToolTimeoutError,
    ToolUnavailableError,
    UnauthorizedTargetError,
)
from location_ip_research.services.nmap_adapter import NmapAdapter
from location_ip_research.services.camera_identification import (
    classify_completed_scan,
)
from location_ip_research.services.ip_range_classifier import classify_ip_range

NMAP_TIMEOUT_SECONDS = 130
NMAP_PROFILE = (
    "-n -sT -sV --version-light --top-ports 20 -T2 "
    "--max-retries 1 --host-timeout 120s --open -oX -"
)


def _environment_flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes"}


def _environment_targets(name: str) -> tuple[str, ...]:
    return tuple(
        target.strip()
        for target in os.environ.get(name, "").split(",")
        if target.strip()
    )


def get_nmap_adapter() -> NmapAdapter:
    try:
        return NmapAdapter(
            enabled=_environment_flag("NMAP_ENABLED"),
            executable=os.environ.get("NMAP_EXECUTABLE") or None,
            allowed_targets=_environment_targets("NMAP_ALLOWED_TARGETS"),
        )
    except InvalidTargetError as error:
        raise ToolUnavailableError(
            "NMAP_ALLOWED_TARGETS must contain only individual IP addresses."
        ) from error


def get_nmap_status() -> dict[str, Any]:
    adapter = get_nmap_adapter()
    return {
        "enabled": adapter.enabled,
        "available": adapter.is_available(),
        "executable": str(adapter.executable_path) if adapter.executable_path else None,
        "allowed_targets": sorted(adapter.allowed_targets),
        "profile": NMAP_PROFILE,
        "authorization_note": (
            "The authorization confirmation is a user attestation, not "
            "independent verification."
        ),
    }


def review_nmap_target(
    *,
    target: str,
    candidate_ip_start: str,
    candidate_ip_end: str,
    authorization_scope: str,
    authorization_confirmed: bool,
) -> dict[str, Any]:
    """Verify one allowlisted IP is within the selected range; never scan it."""
    if authorization_confirmed is not True:
        raise AuthorizationRequiredError(
            "Confirm that you are authorized for this exact target before review."
        )

    adapter = get_nmap_adapter()
    canonical_target = adapter.review_target(
        target,
        authorization_scope=authorization_scope,
    )
    try:
        start_address = ipaddress.ip_address(candidate_ip_start)
        end_address = ipaddress.ip_address(candidate_ip_end)
    except ValueError as error:
        raise InvalidTargetError(
            "The selected candidate must have valid individual IP range boundaries."
        ) from error

    target_address = ipaddress.ip_address(canonical_target)
    if (
        start_address.version != end_address.version
        or start_address.version != target_address.version
        or int(start_address) > int(end_address)
    ):
        raise InvalidTargetError(
            "Candidate range boundaries must be ordered addresses of one IP family."
        )
    if not int(start_address) <= int(target_address) <= int(end_address):
        raise UnauthorizedTargetError(
            "The exact allowlisted IP is outside the selected candidate range."
        )

    nmap_available = adapter.is_available()
    scan_can_be_started = adapter.enabled and nmap_available
    if not adapter.enabled:
        scan_status = "nmap_disabled"
    elif not nmap_available:
        scan_status = "nmap_unavailable"
    else:
        scan_status = "ready_for_separate_manual_initiation"
    return {
        "candidate_ip_start": candidate_ip_start,
        "candidate_ip_end": candidate_ip_end,
        "target": canonical_target,
        "address_family": target_address.version,
        "ip_classification": classify_ip_range(canonical_target, canonical_target),
        "allowlist_status": "exact_ip_allowlisted",
        "authorization_status": "user_attested_not_independently_verified",
        "nmap_enabled": adapter.enabled,
        "nmap_available": nmap_available,
        "scan_can_be_started": scan_can_be_started,
        "scan_status": scan_status,
        "scan_performed": False,
        "profile": NMAP_PROFILE,
        "limitations": [
            "This review validates a single exact allowlisted IP within the selected geographic range; it does not scan.",
            "The authorization scope and confirmation are user attestations, not independent verification.",
            "A DB-IP geographic association is approximate and does not establish physical device location.",
            "A separate manual action is required to submit the exact IP to the existing Nmap controls.",
        ],
    }


def parse_nmap_xml(xml_output: str) -> list[dict[str, Any]]:
    try:
        root = ET.fromstring(xml_output)
    except ET.ParseError as error:
        raise ToolExecutionError("Nmap returned invalid XML output.") from error

    if root.tag != "nmaprun":
        raise ToolExecutionError("Nmap returned an unrecognized XML document.")

    hosts: list[dict[str, Any]] = []
    for host in root.findall("host"):
        status_element = host.find("status")
        addresses = [
            {
                "address": element.get("addr"),
                "type": element.get("addrtype"),
            }
            for element in host.findall("address")
        ]
        hostnames = [
            element.get("name")
            for element in host.findall("hostnames/hostname")
            if element.get("name")
        ]
        ports: list[dict[str, Any]] = []
        for port in host.findall("ports/port"):
            state_element = port.find("state")
            service_element = port.find("service")
            ports.append(
                {
                    "port": int(port.get("portid", "0")),
                    "protocol": port.get("protocol", ""),
                    "state": state_element.get("state", "unknown")
                    if state_element is not None
                    else "unknown",
                    "service": service_element.get("name")
                    if service_element is not None
                    else None,
                    "product": service_element.get("product")
                    if service_element is not None
                    else None,
                    "version": service_element.get("version")
                    if service_element is not None
                    else None,
                    "extra_info": service_element.get("extrainfo")
                    if service_element is not None
                    else None,
                    "tunnel": service_element.get("tunnel")
                    if service_element is not None
                    else None,
                    "ostype": service_element.get("ostype")
                    if service_element is not None
                    else None,
                    "device_type": service_element.get("devicetype")
                    if service_element is not None
                    else None,
                    "method": service_element.get("method")
                    if service_element is not None
                    else None,
                    "service_confidence": service_element.get("conf")
                    if service_element is not None
                    else None,
                    "rpc_number": service_element.get("rpcnum")
                    if service_element is not None
                    else None,
                }
            )
        hosts.append(
            {
                "status": status_element.get("state", "unknown")
                if status_element is not None
                else "unknown",
                "addresses": addresses,
                "hostnames": hostnames,
                "ports": ports,
            }
        )
    return hosts


def run_nmap_scan(
    *,
    target: str,
    authorization_scope: str,
    authorization_confirmed: bool,
) -> dict[str, Any]:
    if authorization_confirmed is not True:
        raise AuthorizationRequiredError(
            "Confirm that you have authorization before starting a scan."
        )

    adapter = get_nmap_adapter()
    if not adapter.enabled:
        raise AdapterDisabledError("Nmap integration is disabled.")

    canonical_target = adapter.authorize_target(
        target,
        authorization_scope=authorization_scope,
    )
    if adapter.executable_path is None:
        raise ToolUnavailableError("The configured Nmap executable is unavailable.")

    command = [
        str(adapter.executable_path),
        "-n",
        "-sT",
        "-sV",
        "--version-light",
        "--top-ports",
        "20",
        "-T2",
        "--max-retries",
        "1",
        "--host-timeout",
        "120s",
        "--open",
        "-oX",
        "-",
        canonical_target,
    ]
    started_at = datetime.now(timezone.utc)
    started_monotonic = time.monotonic()
    try:
        completed = subprocess.run(
            command,
            shell=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=NMAP_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise ToolTimeoutError(
            f"Nmap exceeded its {NMAP_TIMEOUT_SECONDS}-second timeout."
        ) from error
    except OSError as error:
        raise ToolUnavailableError("Nmap could not be started.") from error

    if completed.returncode != 0:
        detail = completed.stderr.strip()[:1000]
        message = f"Nmap exited with status {completed.returncode}."
        if detail:
            message = f"{message} {detail}"
        raise ToolExecutionError(message)

    hosts = parse_nmap_xml(completed.stdout)
    completed_at = datetime.now(timezone.utc).isoformat()
    return {
        "target": canonical_target,
        "status": "completed",
        "started_at": started_at.isoformat(),
        "completed_at": completed_at,
        "elapsed_seconds": round(time.monotonic() - started_monotonic, 3),
        "hosts": hosts,
        "camera_identifications": classify_completed_scan(
            hosts,
            target=canonical_target,
            scan_timestamp=completed_at,
        ),
        "warnings": completed.stderr.strip()[:1000] or None,
        "interpretation_note": (
            "Service observations are time-bound and do not establish ownership "
            "or physical location."
        ),
    }
