from datetime import date
from typing import Any

import httpx
import pytest
from core.schemas.errors import ParseError, PortalDown
from core.schemas.session import PortalSession
from core.scrape.client import PortalClient
from core.scrape.fetch_schedule import (
    COURSE_PAGE_PATH,
    SCHEDULE_PATH,
    fetch_schedule,
    format_schedule_date,
)


def _dummy_session() -> PortalSession:
    return PortalSession(cookies={"JSESSIONID": "dummy_cookie"})


def test_format_schedule_date_zero_padded():
    assert format_schedule_date(date(2026, 11, 1)) == "Nov 01, 2026"
    assert format_schedule_date(date(2026, 11, 30)) == "Nov 30, 2026"


def test_fetch_schedule_visits_and_passes_params():
    expected_data: list[dict[str, Any]] = [
        {"subjectCode": "SUB101", "lectureDate": "Nov 01, 2026"}
    ]
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == COURSE_PAGE_PATH:
            return httpx.Response(200, text="<html>Courses</html>")
        if request.url.path == SCHEDULE_PATH:
            assert request.method == "GET"
            assert request.url.params["termId"] == "3"
            assert request.url.params["subjectwisestudentids"] == "1001,1002"
            assert request.url.params["startDate"] == "Nov 01, 2026"
            assert request.url.params["endDate"] == "Nov 30, 2026"
            return httpx.Response(200, json=expected_data)
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        result = fetch_schedule(
            client,
            term_id="3",
            student_ids="1001,1002",
            start_date=date(2026, 11, 1),
            end_date=date(2026, 11, 30),
        )

    assert result == expected_data
    assert calls == [COURSE_PAGE_PATH, SCHEDULE_PATH]


def test_fetch_schedule_does_not_revisit_course_page():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == COURSE_PAGE_PATH:
            return httpx.Response(200, text="ok")
        if request.url.path == SCHEDULE_PATH:
            return httpx.Response(200, json=[])
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        client.visit(COURSE_PAGE_PATH)
        result = fetch_schedule(
            client,
            term_id="3",
            student_ids="1001",
            start_date=date(2026, 11, 16),
            end_date=date(2026, 11, 16),
        )

    assert result == []
    assert calls == [COURSE_PAGE_PATH, SCHEDULE_PATH]


def test_fetch_schedule_5xx_raises_portal_down():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == COURSE_PAGE_PATH:
            return httpx.Response(200, text="ok")
        return httpx.Response(500, text="Server Error")

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(PortalDown) as exc_info,
    ):
        fetch_schedule(
            client,
            term_id="3",
            student_ids="1001",
            start_date=date(2026, 11, 16),
            end_date=date(2026, 11, 16),
        )
    assert "500" in str(exc_info.value)


def test_fetch_schedule_redirect_raises_parse_error():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == COURSE_PAGE_PATH:
            return httpx.Response(200, text="ok")
        return httpx.Response(302, headers={"location": "/login.htm"})

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(ParseError) as exc_info,
    ):
        fetch_schedule(
            client,
            term_id="3",
            student_ids="1001",
            start_date=date(2026, 11, 16),
            end_date=date(2026, 11, 16),
        )
    assert "302" in str(exc_info.value)
