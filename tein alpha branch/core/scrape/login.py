from urllib.parse import urlparse

import httpx
from core.schemas.credentials import Credentials
from core.schemas.errors import ParseError, PortalDown
from core.schemas.session import PortalSession

LOGIN_URL = "https://nietcloud.niet.co.in/j_spring_security_check"
DEFAULT_TIMEOUT_SECONDS = 15.0
EXPECTED_SUCCESS_PATH = "/home.htm"


def login(
    credentials: Credentials,
    *,
    client: httpx.Client | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> PortalSession:
    """Submit credentials to NIET portal and return an authenticated PortalSession.

    Raises:
        PortalDown: When the portal cannot be reached, times out, or returns a 5xx error.
        ParseError: When the response does not match the expected 302 redirect.
        # UNKNOWN: Failed login behavior is not recorded in the HAR.
        # Once a real failed login response is captured, BadCredentials will be raised here.
    """
    payload = {
        "j_username": credentials.username,
        "j_password": credentials.password.get_secret_value(),
    }

    own_client = client is None
    http = client or httpx.Client(timeout=timeout, follow_redirects=False)

    try:
        response = http.post(LOGIN_URL, data=payload)
    except (httpx.ConnectError, httpx.TimeoutException, httpx.NetworkError) as err:
        raise PortalDown(f"Failed to connect to NIET portal: {err}") from err
    finally:
        if own_client:
            http.close()

    if response.status_code >= 500:
        snippet = response.text[:200].replace("\n", " ").replace("\r", " ")
        raise PortalDown(f"NIET portal returned server error {response.status_code}. Response snippet: {snippet}")

    if response.status_code == 302:
        raw_location = response.headers.get("location", "")
        parsed_path = urlparse(raw_location).path
        cookies = dict(response.cookies)

        if parsed_path == EXPECTED_SUCCESS_PATH and cookies:
            return PortalSession(cookies=cookies)

    # UNKNOWN: We do not yet know the exact failure response format.
    # To avoid falsely reporting BadCredentials on other issues, raise ParseError.
    raise ParseError(
        f"Unexpected login response: status={response.status_code}, location={response.headers.get('location')}"
    )
