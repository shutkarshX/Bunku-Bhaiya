from types import TracebackType
from typing import Any, Self

import httpx
from core.schemas.errors import ParseError, PortalDown
from core.schemas.session import PortalSession

DEFAULT_TIMEOUT_SECONDS = 15.0
BASE_URL = "https://nietcloud.niet.co.in"


class PortalClient:
    """Authenticated HTTP client for NIET Cloud ERP requests.

    Manages session cookies, remembers visited HTML pages to establish
    server-side course/session context without redundant page loads,
    and maps network/HTTP failures to standard domain errors.
    """

    def __init__(
        self,
        session: PortalSession,
        *,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.session = session
        self.timeout = timeout
        self.visited_pages: set[str] = set()
        self._http = httpx.Client(
            base_url=BASE_URL,
            timeout=timeout,
            follow_redirects=False,
            cookies=session.cookies,
            headers=session.headers,
            transport=transport,
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        self._http.close()

    def _get(
        self, path: str, *, params: dict[str, Any] | None = None
    ) -> httpx.Response:
        """Execute a GET request and translate transport/HTTP status failures."""
        try:
            resp = self._http.get(path, params=params)
        except (httpx.ConnectError, httpx.TimeoutException, httpx.NetworkError) as err:
            raise PortalDown(f"Failed to connect to NIET portal: {err}") from err

        if resp.status_code >= 500:
            snippet = resp.text[:200].replace("\n", " ").replace("\r", " ")
            raise PortalDown(
                f"NIET portal returned server error {resp.status_code} calling {path}. Snippet: {snippet}"
            )

        if resp.status_code != 200:
            raise ParseError(
                f"Unexpected status code {resp.status_code} calling {path} (redirect or error)"
            )

        return resp

    def visit(self, path: str) -> None:
        """Visit an HTML page to initialize server-side session context.

        Only executes if the path has not already been visited in this client instance.
        """
        if path in self.visited_pages:
            return

        self._get(path)
        self.visited_pages.add(path)

    def get_json(self, path: str, *, params: dict[str, Any] | None = None) -> Any:
        """Execute a GET request against an ERP JSON endpoint and return the decoded body."""
        resp = self._get(path, params=params)
        try:
            return resp.json()
        except Exception as err:
            raise ParseError(f"Response body from {path} is not valid JSON: {err}") from err

    def get_bytes(self, path: str, *, params: dict[str, Any] | None = None) -> bytes:
        """Execute a GET request expecting raw binary content (e.g. image bytes)."""
        resp = self._get(path, params=params)
        content = resp.content
        if not content or content.lstrip().startswith(b"<"):
            raise ParseError(
                f"Expected binary payload from {path}, got empty or HTML response"
            )
        return content
