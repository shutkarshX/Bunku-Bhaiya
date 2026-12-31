from datetime import UTC, datetime, timedelta

from core.schemas.session import PortalSession
from core.security.vault import decrypt, encrypt
from pydantic import BaseModel, Field

SCHEMA_VERSION = "1"
DEFAULT_TTL_DAYS = 30


class StoredSessionRecord(BaseModel):
    schema_version: str = SCHEMA_VERSION
    username: str
    encrypted_password: str
    session: PortalSession
    threshold: float = 75.0
    include_leaves: bool = True
    unfreezed_present: int = 0
    unfreezed_total: int = 0
    expires_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC) + timedelta(days=DEFAULT_TTL_DAYS)
    )


class InMemorySessionStore:
    """v1 session store interface (swap backing dict for Redis in production)."""

    def __init__(self) -> None:
        self._records: dict[str, str] = {}

    def save(
        self,
        user_id: str,
        *,
        username: str,
        password: str,
        session: PortalSession,
        threshold: float = 75.0,
        include_leaves: bool = True,
        unfreezed_present: int = 0,
        unfreezed_total: int = 0,
    ) -> StoredSessionRecord:
        record = StoredSessionRecord(
            username=username,
            encrypted_password=encrypt(password),
            session=session,
            threshold=threshold,
            include_leaves=include_leaves,
            unfreezed_present=unfreezed_present,
            unfreezed_total=unfreezed_total,
        )
        self._records[f"tein:v1:{user_id}"] = record.model_dump_json()
        return record

    def load(self, user_id: str) -> StoredSessionRecord | None:
        key = f"tein:v1:{user_id}"
        raw = self._records.get(key)
        if raw is None:
            return None
        record = StoredSessionRecord.model_validate_json(raw)
        if record.schema_version != SCHEMA_VERSION or record.expires_at <= datetime.now(UTC):
            self._records.pop(key, None)
            return None
        return record

    def decrypt_password(self, record: StoredSessionRecord) -> str:
        return decrypt(record.encrypted_password)

    def delete(self, user_id: str) -> None:
        self._records.pop(f"tein:v1:{user_id}", None)
