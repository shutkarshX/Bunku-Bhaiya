from datetime import date
from typing import Any

import httpx
import pytest
from core.schemas.errors import ParseError, PortalDown
from core.schemas.session import PortalSession
from core.scrape.client import PortalClient
from core.scrape.fetch_today_schedule import (
    HOME_PAGE_PATH,
    TODAY_SCHEDULE_PATH,
    fetch_today_schedule,
    format_today_schedule_date,
)


def _dummy_session() -> PortalSession:
    return PortalSession(cookies={"JSESSIONID": "dummy_cookie"})


def test_format_today_schedule_date_no_zero_padding():
    assert format_today_schedule_date(date(2026, 12, 2)) == "Dec 2,2026"
    assert format_today_schedule_date(date(2026, 11, 16)) == "Nov 16,2026"


def test_fetch_today_schedule_visits_home_and_passes_date():
    expected_data: list[dict[str, Any]] = [
        {"timetable": [{"sub": "SUB101", "startTimeHHMMA": "09:10 AM"}]}
    ]
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == HOME_PAGE_PATH:
            return httpx.Response(200, text="<html>Home</html>")
        if request.url.path == TODAY_SCHEDULE_PATH:
            assert request.method == "GET"
            assert request.url.params["date"] == "Dec 2,2026"
            return httpx.Response(200, json=expected_data)
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        result = fetch_today_schedule(client, target_date=date(2026, 12, 2))

    assert result == expected_data
    assert calls == [HOME_PAGE_PATH, TODAY_SCHEDULE_PATH]


def test_fetch_today_schedule_does_not_revisit_home():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == HOME_PAGE_PATH:
            return httpx.Response(200, text="<html>Home</html>")
        if request.url.path == TODAY_SCHEDULE_PATH:
            return httpx.Response(200, json=[{"timetable": []}])
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        client.visit(HOME_PAGE_PATH)
        result = fetch_today_schedule(client, target_date=date(2026, 11, 16))

    assert result == [{"timetable": []}]
    assert calls == [HOME_PAGE_PATH, TODAY_SCHEDULE_PATH]


def test_fetch_today_schedule_5xx_raises_portal_down():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == HOME_PAGE_PATH:
            return httpx.Response(200, text="ok")
        return httpx.Response(500, text="Server Error")

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(PortalDown) as exc_info,
    ):
        fetch_today_schedule(client, target_date=date(2026, 12, 2))
    assert "500" in str(exc_info.value)


def test_fetch_today_schedule_redirect_raises_parse_error():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == HOME_PAGE_PATH:
            return httpx.Response(200, text="ok")
        return httpx.Response(302, headers={"location": "/login.htm"})

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(ParseError) as exc_info,
    ):
        fetch_today_schedule(client, target_date=date(2026, 12, 2))
    assert "302" in str(exc_info.value)
