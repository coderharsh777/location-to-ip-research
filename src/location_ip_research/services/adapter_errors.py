"""Shared errors raised by optional tool adapter preflight checks."""


class AdapterError(RuntimeError):
    """Base error for optional adapter readiness and authorization failures."""


class AdapterDisabledError(AdapterError):
    """Raised when an adapter is used while disabled."""


class ToolUnavailableError(AdapterError):
    """Raised when the external tool or installation is unavailable."""


class ToolExecutionError(AdapterError):
    """Raised when an external tool exits unsuccessfully or returns invalid data."""


class ToolTimeoutError(ToolExecutionError):
    """Raised when an external tool exceeds its configured execution timeout."""


class AuthorizationRequiredError(AdapterError):
    """Raised when an explicit authorization scope is missing."""


class InvalidTargetError(AdapterError):
    """Raised when a target is not a permitted individual address or hostname."""


class UnauthorizedTargetError(AdapterError):
    """Raised when a target is not in the explicit allowlist."""


class InvalidModuleSelectionError(AdapterError):
    """Raised when a requested SpiderFoot module is not individually approved."""
