"""Disabled-by-default SpiderFoot installation and passive-policy checks.

This adapter deliberately does not start SpiderFoot or launch investigations.
"""

from __future__ import annotations

import os
from pathlib import Path

from location_ip_research.services.adapter_errors import (
    AdapterDisabledError,
    ToolUnavailableError,
)


class SpiderFootAdapter:
    """Check a local SpiderFoot checkout without invoking its web server."""

    def __init__(
        self,
        *,
        enabled: bool = False,
        installation_path: str | Path | None = None,
        passive_only: bool = True,
    ) -> None:
        if not isinstance(enabled, bool):
            raise TypeError("enabled must be a boolean")
        if passive_only is not True:
            raise ValueError("SpiderFoot adapter supports passive-only policy")
        self.enabled = enabled
        configured_path = installation_path
        if configured_path is None:
            configured_path = (
                os.environ.get("SPIDERFOOT_HOME") or r"D:\Tools\spiderfoot"
            )
        self.installation_path = (
            Path(configured_path).expanduser() if configured_path else None
        )
        self.passive_only = True

    def is_available(self) -> bool:
        if self.installation_path is None:
            return False
        try:
            return (self.installation_path / "sf.py").is_file()
        except OSError:
            return False

    def assert_ready(self) -> None:
        """Check configuration only; never start the service or an investigation."""
        if not self.enabled:
            raise AdapterDisabledError("SpiderFoot adapter is disabled")
        if not self.is_available():
            raise ToolUnavailableError("SpiderFoot installation is unavailable")
