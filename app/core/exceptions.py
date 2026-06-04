"""
Domain-specific exceptions.

Every exception carries a user-facing message and a machine-readable
code so callers (and the API layer) can react appropriately.
"""


class KAIError(Exception):
    """Base exception for all KAI-related errors."""

    def __init__(self, message: str, code: str = "KAI_ERROR") -> None:
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")


class BrowserNotReady(KAIError):
    """The headless browser has not finished initialising."""

    def __init__(self) -> None:
        super().__init__("Browser is still starting up, please retry.", "BROWSER_NOT_READY")


class CloudflareBlocked(KAIError):
    """Cloudflare challenge could not be bypassed."""

    def __init__(self, detail: str = "") -> None:
        msg = "Cloudflare challenge blocked the request" + (f": {detail}" if detail else "")
        super().__init__(msg, "CLOUDFLARE_BLOCKED")


class NavigationFailed(KAIError):
    """Page navigation (form submit / redirect) failed."""

    def __init__(self, detail: str = "") -> None:
        super().__init__(f"Navigation failed: {detail}", "NAVIGATION_FAILED")


class NoDataFound(KAIError):
    """The search returned zero results."""

    def __init__(self, origin: str, dest: str, date: str) -> None:
        super().__init__(
            f"No schedule found for {origin} → {dest} on {date}",
            "NO_DATA",
        )


class InvalidOrigin(KAIError):
    """The requested origin station is not supported."""

    def __init__(self, origin: str) -> None:
        super().__init__(f"Unknown origin: {origin}", "INVALID_ORIGIN")
