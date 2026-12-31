from core.schemas.credentials import Credentials
from pydantic import SecretStr


def test_credentials_password_not_leaked():
    raw_password = "SuperSecretPassword123"
    creds = Credentials(username="0251CSDS248", password=SecretStr(raw_password))

    # Test repr() masking
    assert raw_password not in repr(creds)
    assert "**********" in repr(creds)

    # Test str() masking
    assert raw_password not in str(creds)
    assert "**********" in str(creds)

    # Test model_dump_json() masking
    json_dump = creds.model_dump_json()
    assert raw_password not in json_dump
    assert "**********" in json_dump

    # Only explicit .get_secret_value() exposes the underlying secret
    assert creds.password.get_secret_value() == raw_password
