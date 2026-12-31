from datetime import UTC, datetime, timedelta

from core.schemas.session import PortalSession


def test_portal_session_roundtrip():
    now = datetime.now(UTC)
    expires = now + timedelta(milliseconds=1800000)
    session = PortalSession(
        cookies={"JSESSIONID": "dummy_cookie_val"},
        headers={"X-Juno-Activity-Token": "token123"},
        created_at=now,
        expires_at=expires,
    )

    json_data = session.model_dump_json()
    restored = PortalSession.model_validate_json(json_data)

    assert restored.cookies == {"JSESSIONID": "dummy_cookie_val"}
    assert restored.headers == {"X-Juno-Activity-Token": "token123"}
    assert restored.created_at == now
    assert restored.expires_at == expires
