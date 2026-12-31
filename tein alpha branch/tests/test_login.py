import httpx
from core.schemas.credentials import Credentials
from core.schemas.errors import ParseError, PortalDown
from core.scrape.login import LOGIN_URL, login
from pydantic import SecretStr


def test_login_success_mocked():
    creds = Credentials(username="test_user", password=SecretStr("secret_pass"))

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == LOGIN_URL
        assert b"j_username=test_user" in request.content
        assert b"j_password=secret_pass" in request.content

        headers = {
            "Location": "/home.htm",
            "Set-Cookie": "JSESSIONID=dummy_val; Path=/",
        }
        return httpx.Response(status_code=302, headers=headers)

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        session = login(creds, client=client)

    assert "JSESSIONID" in session.cookies
    assert session.cookies["JSESSIONID"] == "dummy_val"


def test_login_redirect_with_next_param_does_not_pass():
    # Location like /login.htm?next=/home.htm must NOT pass
    creds = Credentials(username="test_user", password=SecretStr("secret_pass"))

    def handler(request: httpx.Request) -> httpx.Response:
        headers = {
            "Location": "/login.htm?next=/home.htm",
            "Set-Cookie": "JSESSIONID=dummy_val; Path=/",
        }
        return httpx.Response(status_code=302, headers=headers)

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        try:
            login(creds, client=client)
            assert False, "Should have raised ParseError for /login.htm?next=/home.htm"
        except ParseError:
            pass


def test_login_missing_cookies_does_not_pass():
    # Redirect to /home.htm without session cookies must NOT pass
    creds = Credentials(username="test_user", password=SecretStr("secret_pass"))

    def handler(request: httpx.Request) -> httpx.Response:
        headers = {"Location": "/home.htm"}
        return httpx.Response(status_code=302, headers=headers)

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        try:
            login(creds, client=client)
            assert False, "Should have raised ParseError when cookies are missing"
        except ParseError:
            pass


def test_login_network_failure_raises_portal_down():
    creds = Credentials(username="test_user", password=SecretStr("secret_pass"))

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused")

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        try:
            login(creds, client=client)
            assert False, "Should have raised PortalDown"
        except PortalDown:
            pass


def test_login_unexpected_status_raises_parse_error():
    creds = Credentials(username="test_user", password=SecretStr("secret_pass"))

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=200, text="Login Page")

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        try:
            login(creds, client=client)
            assert False, "Should have raised ParseError"
        except ParseError:
            pass
