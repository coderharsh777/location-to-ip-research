"""Pure camera/NVR identification from completed Nmap service metadata."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from location_ip_research.services.ip_range_classifier import classify_ip_range

_CAMERA_DESCRIPTION = re.compile(
    r"\b(?:ip[\s-]?camera|network camera|security camera|surveillance camera|"
    r"cctv|webcam)\b",
    re.IGNORECASE,
)
_RECORDER_DESCRIPTION = re.compile(
    r"\b(?:nvr|dvr|xvr|network video recorder|video recorder|"
    r"surveillance recorder)\b",
    re.IGNORECASE,
)
_MODEL_PATTERNS = (
    re.compile(r"\bDS-[A-Z0-9]+(?:-[A-Z0-9]+)*\b", re.IGNORECASE),
    re.compile(r"\b(?:NVR|DVR|XVR)\d[A-Z0-9-]*\b", re.IGNORECASE),
    re.compile(r"\b(?:IPC|NVR|XVR|DHI|RLC|RLN)-[A-Z0-9-]{3,}\b", re.IGNORECASE),
    re.compile(r"\b(?:XNV|QNV|PNO|XND|QND|PND)-[A-Z0-9-]{2,}\b", re.IGNORECASE),
)
_AXIS_MODEL = re.compile(r"\b[MPQ]\d{4,5}\b", re.IGNORECASE)
_MANUFACTURERS = (
    (re.compile(r"\bhikvision\b", re.IGNORECASE), "Hikvision"),
    (re.compile(r"\bdahua\b", re.IGNORECASE), "Dahua"),
    (re.compile(r"\baxis(?: communications)?\b", re.IGNORECASE), "Axis"),
    (re.compile(r"\b(?:hanwha|wisenet)\b", re.IGNORECASE), "Hanwha Vision"),
    (re.compile(r"\bbosch\b", re.IGNORECASE), "Bosch"),
    (re.compile(r"\bvivotek\b", re.IGNORECASE), "Vivotek"),
    (re.compile(r"\buniview\b", re.IGNORECASE), "Uniview"),
    (re.compile(r"\breolink\b", re.IGNORECASE), "Reolink"),
    (re.compile(r"\bamcrest\b", re.IGNORECASE), "Amcrest"),
    (re.compile(r"\bfoscam\b", re.IGNORECASE), "Foscam"),
    (re.compile(r"\bmobotix\b", re.IGNORECASE), "Mobotix"),
    (re.compile(r"\bavigilon\b", re.IGNORECASE), "Avigilon"),
    (re.compile(r"\blorex\b", re.IGNORECASE), "Lorex"),
    (re.compile(r"\btiandy\b", re.IGNORECASE), "Tiandy"),
    (re.compile(r"\bpelco\b", re.IGNORECASE), "Pelco"),
    (re.compile(r"\bgeovision\b", re.IGNORECASE), "GeoVision"),
    (re.compile(r"\bmilesight\b", re.IGNORECASE), "Milesight"),
)
_CAMERA_SERVICES = {"rtsp", "onvif", "mjpeg"}
_GENERIC_SERVER = re.compile(
    r"\b(?:apache(?: httpd)?|nginx|microsoft-iis|iis|openssh|lighttpd|caddy)\b",
    re.IGNORECASE,
)

_LIMITATIONS = [
    "Service banners can be incomplete, inaccurate, or spoofed; this is a potential identification only.",
    "not_camera means no camera-specific evidence was found; it is not proof the host is not a camera.",
    "No authentication, credential attempts, video streams, snapshots, or additional scans are performed.",
    "A DB-IP geographic association may be unresolved and is approximate; it does not establish physical device location.",
]


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _detected_services(host: Mapping[str, Any]) -> list[dict[str, Any]]:
    ports = host.get("ports")
    if not isinstance(ports, list):
        return []

    detected: list[dict[str, Any]] = []
    for port in ports:
        if not isinstance(port, Mapping) or _text(port.get("state")).lower() != "open":
            continue
        detected.append(
            {
                key: value
                for key in (
                    "port",
                    "protocol",
                    "state",
                    "service",
                    "product",
                    "version",
                    "extra_info",
                    "tunnel",
                    "ostype",
                    "device_type",
                    "method",
                    "service_confidence",
                    "rpc_number",
                )
                if (value := port.get(key)) is not None and value != ""
            }
        )
    return detected


def _manufacturer(metadata: str) -> str | None:
    for pattern, manufacturer in _MANUFACTURERS:
        if pattern.search(metadata):
            return manufacturer
    return None


def _model(metadata: str, manufacturer: str | None) -> str | None:
    for pattern in _MODEL_PATTERNS:
        match = pattern.search(metadata)
        if match:
            return match.group(0).upper()
    if manufacturer == "Axis":
        match = _AXIS_MODEL.search(metadata)
        if match:
            return match.group(0).upper()
    return None


def classify_nmap_host(
    host: Mapping[str, Any],
    *,
    target: str,
    scan_timestamp: str,
) -> dict[str, Any]:
    """Return a potential device label using only the supplied Nmap metadata."""
    services = _detected_services(host)
    metadata = " ".join(
        _text(service.get(field))
        for service in services
        for field in (
            "service",
            "product",
            "version",
            "extra_info",
            "tunnel",
            "ostype",
            "device_type",
        )
    )
    normalized_services = {
        _text(service.get("service")).lower() for service in services
    }
    manufacturer = _manufacturer(metadata)
    model = _model(metadata, manufacturer)

    recorder_match = _RECORDER_DESCRIPTION.search(metadata)
    camera_match = _CAMERA_DESCRIPTION.search(metadata)
    camera_services = sorted(normalized_services & _CAMERA_SERVICES)
    web_service_present = bool(
        normalized_services & {"http", "https", "ssl/http", "http-proxy"}
    )
    reasons: list[str] = []

    if recorder_match:
        result_label = "potential_nvr"
        confidence = "high"
        reasons.append(
            f"Nmap service metadata explicitly contains recorder indicator "
            f"'{recorder_match.group(0)}'."
        )
    elif camera_match:
        result_label = "potential_camera"
        confidence = "high"
        reasons.append(
            f"Nmap service metadata explicitly contains camera indicator "
            f"'{camera_match.group(0)}'."
        )
    elif camera_services:
        result_label = "potential_camera"
        confidence = "medium" if "onvif" in camera_services else "low"
        reasons.append(
            "Nmap identified camera/video-related service metadata: "
            + ", ".join(camera_services)
            + "."
        )
        if manufacturer:
            confidence = "high" if "onvif" in camera_services else "medium"
            reasons.append(
                f"The service metadata also names potential manufacturer {manufacturer}."
            )
    elif manufacturer and web_service_present:
        result_label = "potential_camera"
        confidence = "low"
        reasons.append(
            f"Nmap identified a web service and potential manufacturer {manufacturer}, "
            "but no camera-specific product or protocol."
        )
    elif _GENERIC_SERVER.search(metadata):
        result_label = "not_camera"
        confidence = "low"
        reasons.append(
            "Only generic server software was identified; no camera-specific "
            "product or protocol was detected."
        )
    elif services:
        result_label = "insufficient_evidence"
        confidence = "low"
        reasons.append(
            "The available open-service metadata does not identify a camera, NVR, "
            "or a sufficiently specific alternative."
        )
    else:
        result_label = "insufficient_evidence"
        confidence = "low"
        reasons.append("No open service metadata was available for classification.")

    return {
        "ip_address": target,
        "result_label": result_label,
        "potential_manufacturer": manufacturer,
        "possible_model": model,
        "detected_services": services,
        "confidence": confidence,
        "confidence_reasons": reasons,
        "evidence_source": (
            "Nmap service name, product, version, and available service metadata "
            "from a completed, explicitly authorized scan"
        ),
        "scan_timestamp": scan_timestamp,
        "ip_classification": classify_ip_range(target, target),
        "geographic_association": {
            "source": "DB-IP",
            "status": "unresolved",
            "country": None,
            "region": None,
            "city": None,
            "latitude": None,
            "longitude": None,
        },
        "camera_location": {
            "status": "not_established",
            "latitude": None,
            "longitude": None,
            "interpretation": (
                "Physical camera location is not established by scan metadata "
                "or IP geographic association."
            ),
        },
        "limitations": list(_LIMITATIONS),
    }


def classify_completed_scan(
    hosts: Sequence[Mapping[str, Any]],
    *,
    target: str,
    scan_timestamp: str,
) -> list[dict[str, Any]]:
    """Classify hosts after the caller has completed and authorized the scan."""
    return [
        classify_nmap_host(host, target=target, scan_timestamp=scan_timestamp)
        for host in hosts
    ]
