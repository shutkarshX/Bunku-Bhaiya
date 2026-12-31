class TeinError(Exception):
    """Base error for all TEIN domain exceptions."""


class BadCredentials(TeinError):
    """Raised when portal login fails due to incorrect username or password."""


class SessionExpired(TeinError):
    """Raised when the portal session cookies or token are no longer valid."""


class PortalDown(TeinError):
    """Raised when the college ERP is unreachable, times out, or returns 5xx."""


class ParseError(TeinError):
    """Raised when a portal payload does not match the expected schema."""
