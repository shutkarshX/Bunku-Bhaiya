import httpx
import pytest
from core.schemas.errors import ParseError, PortalDown
from core.schemas.session import PortalSession
from core.scrape.client import PortalClient
from core.scrape.fetch_dashboard_percentage import (
    DASHBOARD_PERCENTAGE_PATH,
    HOME_PAGE_PATH,
    fetch_dashboard_percentage,
)


def _dummy_session() -> PortalSession:
    return PortalSession(cookies={"JSESSIONID": "dummy_cookie"})


def test_fetch_dashboard_percentage_visits_home_then_fetches():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == HOME_PAGE_PATH:
            return httpx.Response(200, text="<html>Home</html>")
        if request.url.path == DASHBOARD_PERCENTAGE_PATH:
            assert request.method == "GET"
            return httpx.Response(
                200,
                text="79.46",
                headers={"content-type": "text/plain; charset=UTF-8"},
            )
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        result = fetch_dashboard_percentage(client)

    assert result == 79.46
    assert calls == [HOME_PAGE_PATH, DASHBOARD_PERCENTAGE_PATH]


def test_fetch_dashboard_percentage_does_not_revisit_home():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == HOME_PAGE_PATH:
            return httpx.Response(200, text="<html>Home</html>")
        if request.url.path == DASHBOARD_PERCENTAGE_PATH:
            return httpx.Response(200, text="79.46")
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        client.visit(HOME_PAGE_PATH)
        result = fetch_dashboard_percentage(client)

    assert result == 79.46
    assert calls == [HOME_PAGE_PATH, DASHBOARD_PERCENTAGE_PATH]


def test_fetch_dashboard_percentage_empty_or_problem_body_raises_parse_error():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == HOME_PAGE_PATH:
            return httpx.Response(200, text="<html>Home</html>")
        return httpx.Response(200, text="")

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(ParseError),
    ):
        fetch_dashboard_percentage(client)


def test_fetch_dashboard_percentage_redirect_raises_parse_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"location": "/login.htm"})

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(ParseError) as exc_info,
    ):
        fetch_dashboard_percentage(client)
    assert "302" in str(exc_info.value)


def test_fetch_dashboard_percentage_5xx_raises_portal_down():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == HOME_PAGE_PATH:
            return httpx.Response(200, text="ok")
        return httpx.Response(500, text="Server Error")

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(PortalDown) as exc_info,
    ):
        fetch_dashboard_percentage(client)
    assert "500" in str(exc_info.value)


def test_fetch_dashboard_percentage_timeout_raises_portal_down():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Timed out")

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(PortalDown),
    ):
        fetch_dashboard_percentage(client)
