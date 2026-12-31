from datetime import UTC, datetime

from pydantic import BaseModel, Field


def _now() -> datetime:
    """Return timezone-aware current UTC time."""
    return datetime.now(UTC)


class PortalSession(BaseModel):
    """Serializable portal session state for storage in Redis or browser."""

    cookies: dict[str, str] = Field(default_factory=dict)
    headers: dict[str, str] = Field(default_factory=dict)  # UNKNOWN: exact required X-Juno headers
    created_at: datetime = Field(default_factory=_now)
    expires_at: datetime | None = None
