"""Explicit SpiderFoot 4.0 investigations through its local web UI interface."""

import html
import http.client
import ipaddress
import json
import os
import re
import threading
from typing import Any
from urllib.parse import urlencode, urlsplit

from location_ip_research.services.adapter_errors import (
    AdapterDisabledError,
    AuthorizationRequiredError,
    InvalidModuleSelectionError,
    InvalidTargetError,
    ToolExecutionError,
    ToolUnavailableError,
    UnauthorizedTargetError,
)
from location_ip_research.services.spiderfoot_adapter import SpiderFootAdapter

SPIDERFOOT_VERSION = "4.0.0"
SPIDERFOOT_DEFAULT_URL = "http://127.0.0.1:5001"
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
MAX_FINDINGS = 500
REVIEWED_MODULES = {
    "sfp_ripe": {
        "target_type": "ip",
        "name": "RIPE registry lookup",
        "description": (
            "Queries RIPEstat network and WHOIS APIs for the selected IP. "
            "It may return related registry prefixes; it does not probe hosts."
        ),
    },
    "sfp_whois": {
        "target_type": "domain",
        "name": "Domain WHOIS lookup",
        "description": (
            "Queries the public WHOIS service for the selected domain. "
            "It does not probe the target host."
        ),
    },
}
TERMINAL_SCAN_STATES = {"FINISHED", "ABORTED", "ERROR-FAILED"}
_SPIDERFOOT_SCANS: dict[str, dict[str, Any]] = {}
_SPIDERFOOT_SCANS_LOCK = threading.Lock()


def _environment_flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes"}


def normalize_spiderfoot_target(value: str) -> tuple[str, str]:
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or "%" in value
    ):
        raise InvalidTargetError("Target must be one unpadded IP address or domain.")

    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        if any(character in value for character in "/:@?#*[]") or any(
            character.isspace() for character in value
        ):
            raise InvalidTargetError("Target must be an individual IP address or domain.")
        candidate = value[:-1] if value.endswith(".") else value
        if value.endswith("."):
            try:
                ipaddress.ip_address(candidate)
            except ValueError:
                pass
            else:
                raise InvalidTargetError("IP addresses must not include a trailing dot.")
        try:
            target = candidate.encode("idna").decode("ascii").lower()
        except UnicodeError as error:
            raise InvalidTargetError("Target is not a valid domain name.") from error
        labels = target.split(".")
        if (
            not target
            or len(target) > 253
            or any(
                not label
                or len(label) > 63
                or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label)
                for label in labels
            )
        ):
            raise InvalidTargetError("Target is not a valid domain name.")
        return target, "domain"

    if address.is_unspecified or address.is_multicast:
        raise InvalidTargetError("Unspecified and multicast IP targets are not allowed.")
    if (
        isinstance(address, ipaddress.IPv4Address)
        and address == ipaddress.IPv4Address("255.255.255.255")
    ):
        raise InvalidTargetError("IPv4 limited broadcast is not allowed.")
    return address.compressed, "ip"


def _allowed_targets() -> tuple[str, ...]:
    raw_targets = os.environ.get("SPIDERFOOT_ALLOWED_TARGETS", "")
    targets: list[str] = []
    for raw_target in raw_targets.split(","):
        candidate = raw_target.strip()
        if not candidate:
            continue
        try:
            normalized, _ = normalize_spiderfoot_target(candidate)
        except InvalidTargetError as error:
            raise ToolUnavailableError(
                "SPIDERFOOT_ALLOWED_TARGETS must contain only individual IPs or domains."
            ) from error
        targets.append(normalized)
    return tuple(dict.fromkeys(targets))


def _get_adapter() -> SpiderFootAdapter:
    return SpiderFootAdapter(
        enabled=_environment_flag("SPIDERFOOT_ENABLED"),
        installation_path=os.environ.get("SPIDERFOOT_HOME") or r"D:\Tools\spiderfoot",
    )


def _installed_version(adapter: SpiderFootAdapter) -> str | None:
    if adapter.installation_path is None:
        return None
    version_path = adapter.installation_path / "VERSION"
    try:
        version = version_path.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    prefix = "SpiderFoot "
    return version[len(prefix):] if version.startswith(prefix) else version


def _server_address() -> tuple[str, int, str]:
    base_url = os.environ.get("SPIDERFOOT_URL", SPIDERFOOT_DEFAULT_URL).rstrip("/")
    try:
        parsed = urlsplit(base_url)
        hostname = parsed.hostname
        port = parsed.port or 5001
    except ValueError as error:
        raise ToolUnavailableError("SPIDERFOOT_URL is not a valid local URL.") from error

    is_loopback = False
    if hostname:
        try:
            is_loopback = ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            is_loopback = hostname.lower() == "localhost"
    if (
        parsed.scheme != "http"
        or not hostname
        or not is_loopback
        or parsed.username
        or parsed.password
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ToolUnavailableError(
            "SpiderFoot must be configured on a local HTTP loopback address."
        )
    return hostname, port, base_url


def get_spiderfoot_status() -> dict[str, Any]:
    adapter = _get_adapter()
    version = _installed_version(adapter)
    host, port, base_url = _server_address()
    return {
        "enabled": adapter.enabled,
        "available": adapter.is_available() and version == SPIDERFOOT_VERSION,
        "installation_path": (
            str(adapter.installation_path) if adapter.installation_path else None
        ),
        "version": version,
        "expected_version": SPIDERFOOT_VERSION,
        "server_url": base_url,
        "server_status": "checked only after an explicit investigation request",
        "allowed_targets": list(_allowed_targets()),
        "reviewed_modules": [
            {"id": module_id, **details}
            for module_id, details in REVIEWED_MODULES.items()
        ],
        "passive_module_warning": (
            "SpiderFoot's passive label is not a safety guarantee. Only the "
            "listed modules are accepted, and their external queries are disclosed."
        ),
    }


class SpiderFootClient:
    def __init__(self) -> None:
        self.host, self.port, self.base_url = _server_address()

    def _request_json(
        self,
        method: str,
        endpoint: str,
        form_data: dict[str, str] | None = None,
    ) -> Any:
        body = urlencode(form_data).encode("ascii") if form_data is not None else None
        headers = {"Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        connection = http.client.HTTPConnection(
            self.host,
            self.port,
            timeout=10,
        )
        try:
            connection.request(method, endpoint, body=body, headers=headers)
            response = connection.getresponse()
            if response.status != 200:
                raise ToolUnavailableError(
                    f"SpiderFoot returned HTTP {response.status}."
                )
            raw_body = response.read(MAX_RESPONSE_BYTES + 1)
        except ToolUnavailableError:
            raise
        except (OSError, TimeoutError, http.client.HTTPException) as error:
            raise ToolUnavailableError(
                "SpiderFoot local service is unavailable or timed out."
            ) from error
        finally:
            connection.close()

        if len(raw_body) > MAX_RESPONSE_BYTES:
            raise ToolExecutionError("SpiderFoot response exceeded the size limit.")
        try:
            return json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ToolExecutionError("SpiderFoot returned invalid JSON.") from error

    def verify_service(self, modules: list[str]) -> None:
        installed_version = _installed_version(_get_adapter())
        if installed_version != SPIDERFOOT_VERSION:
            raise ToolUnavailableError(
                f"SpiderFoot {SPIDERFOOT_VERSION} source is required; found "
                f"{installed_version or 'unknown'}."
            )
        ping = self._request_json("GET", "/ping")
        if (
            not isinstance(ping, list)
            or len(ping) < 2
            or ping[0] != "SUCCESS"
            or ping[1] != SPIDERFOOT_VERSION
        ):
            raise ToolUnavailableError(
                "The local SpiderFoot service version does not match 4.0.0."
            )
        available_modules = self._request_json("GET", "/modules")
        if not isinstance(available_modules, list):
            raise ToolExecutionError("SpiderFoot returned an invalid module list.")
        names = {
            entry.get("name")
            for entry in available_modules
            if isinstance(entry, dict) and isinstance(entry.get("name"), str)
        }
        missing = sorted(set(modules).difference(names))
        if missing:
            raise ToolUnavailableError(
                f"Reviewed SpiderFoot module(s) unavailable: {', '.join(missing)}."
            )

    def start_investigation(
        self,
        target: str,
        modules: list[str],
    ) -> str:
        response = self._request_json(
            "POST",
            "/startscan",
            {
                "scanname": "Location-to-IP Research",
                "scantarget": target,
                "modulelist": ",".join(modules),
                "typelist": "",
                "usecase": "",
            },
        )
        if not isinstance(response, list) or len(response) < 2:
            raise ToolExecutionError("SpiderFoot returned an invalid start response.")
        if response[0] != "SUCCESS":
            detail = str(response[1])[:500]
            raise ToolExecutionError(f"SpiderFoot could not start the investigation: {detail}")
        scan_id = response[1]
        if not isinstance(scan_id, str) or not re.fullmatch(
            r"[A-Za-z0-9_-]{1,128}", scan_id
        ):
            raise ToolExecutionError("SpiderFoot returned an invalid investigation ID.")
        return scan_id

    def get_investigation(self, scan_id: str) -> dict[str, Any]:
        from urllib.parse import quote

        status_data = self._request_json(
            "GET",
            f"/scanstatus?id={quote(scan_id, safe='')}",
        )
        if not isinstance(status_data, list) or len(status_data) < 6:
            raise ToolUnavailableError("SpiderFoot investigation status was not found.")
        status = status_data[5]
        result: dict[str, Any] = {
            "scan_id": scan_id,
            "target": status_data[1],
            "status": status,
            "started_at": status_data[3],
            "finished_at": status_data[4],
            "findings": [],
            "findings_truncated": False,
        }
        if status in TERMINAL_SCAN_STATES:
            rows = self._request_json(
                "GET",
                f"/scaneventresults?id={quote(scan_id, safe='')}",
            )
            if not isinstance(rows, list):
                raise ToolExecutionError("SpiderFoot returned invalid investigation findings.")
            if any(not isinstance(row, list) or len(row) < 11 for row in rows):
                raise ToolExecutionError("SpiderFoot returned malformed investigation findings.")
            result["findings"] = [
                {
                    "observed_at": row[0],
                    "value": html.unescape(str(row[1])),
                    "source_data": html.unescape(str(row[2])),
                    "module": row[3],
                    "confidence": row[4],
                    "risk": row[6],
                    "event_type": row[10],
                }
                for row in rows[:MAX_FINDINGS]
            ]
            result["findings_truncated"] = len(rows) > MAX_FINDINGS
        return result


def start_spiderfoot_investigation(
    *,
    target: str,
    modules: list[str],
    authorization_scope: str,
    authorization_confirmed: bool,
) -> dict[str, Any]:
    if authorization_confirmed is not True:
        raise AuthorizationRequiredError(
            "Confirm that you are authorized before starting an investigation."
        )
    if not isinstance(authorization_scope, str) or not authorization_scope.strip():
        raise AuthorizationRequiredError("A documented authorization scope is required.")

    adapter = _get_adapter()
    adapter.assert_ready()
    installed_version = _installed_version(adapter)
    if installed_version != SPIDERFOOT_VERSION:
        raise ToolUnavailableError(
            f"SpiderFoot {SPIDERFOOT_VERSION} source is required; found "
            f"{installed_version or 'unknown'}."
        )

    normalized_target, target_type = normalize_spiderfoot_target(target)
    allowed_targets = _allowed_targets()
    if normalized_target not in allowed_targets:
        raise UnauthorizedTargetError(
            "Target is not in the explicit SpiderFoot allowlist."
        )

    valid_module_ids = {
        module_id
        for module_id, details in REVIEWED_MODULES.items()
        if details["target_type"] == target_type
    }
    if (
        not modules
        or len(modules) != 1
        or len(set(modules)) != len(modules)
        or modules[0] not in valid_module_ids
    ):
        raise InvalidModuleSelectionError(
            "Select exactly one reviewed module compatible with the target type."
        )

    client = SpiderFootClient()
    client.verify_service(modules)
    scan_id = client.start_investigation(normalized_target, modules)
    with _SPIDERFOOT_SCANS_LOCK:
        _SPIDERFOOT_SCANS[scan_id] = {
            "target": normalized_target,
            "modules": list(modules),
        }
    return {
        "scan_id": scan_id,
        "target": normalized_target,
        "status": "STARTING",
        "modules": list(modules),
        "authorization_note": (
            "The authorization confirmation is a user attestation, not "
            "independent verification."
        ),
    }


def get_spiderfoot_investigation(scan_id: str) -> dict[str, Any]:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", scan_id):
        raise InvalidTargetError("Invalid SpiderFoot investigation ID.")
    with _SPIDERFOOT_SCANS_LOCK:
        if scan_id not in _SPIDERFOOT_SCANS:
            raise UnauthorizedTargetError(
                "Investigation was not started from this dashboard session."
            )
    return SpiderFootClient().get_investigation(scan_id)
