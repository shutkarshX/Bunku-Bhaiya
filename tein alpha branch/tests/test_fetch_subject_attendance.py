from typing import Any

import httpx
import pytest
from core.schemas.errors import ParseError, PortalDown
from core.schemas.session import PortalSession
from core.scrape.client import PortalClient
from core.scrape.fetch_subject_attendance import (
    COURSE_PAGE_PATH,
    SUBJECT_ATTENDANCE_PATH,
    fetch_subject_attendance,
)


def _dummy_session() -> PortalSession:
    return PortalSession(cookies={"JSESSIONID": "dummy_cookie"})


def test_fetch_subject_attendance_visits_and_passes_param():
    expected_data: list[dict[str, Any]] = [
        {
            "Date": "Jul 14, 2026",
            "presenty": "P",
            "stime": "09:10 AM",
            "etime": "10:00 AM",
            "sessionNo": "1",
            "noOfConsicativeLectur": "1",
            "isMackupClass": "",
        }
    ]
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == COURSE_PAGE_PATH:
            return httpx.Response(200, text="<html>Courses</html>")
        if request.url.path == SUBJECT_ATTENDANCE_PATH:
            assert request.method == "GET"
            assert request.url.params["encoSubjectwiseStudentId"] == "999001"
            return httpx.Response(200, json=expected_data)
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        result = fetch_subject_attendance(
            client, enco_subjectwise_student_id="999001"
        )

    assert result == expected_data
    assert calls == [COURSE_PAGE_PATH, SUBJECT_ATTENDANCE_PATH]


def test_fetch_subject_attendance_does_not_revisit_course_page():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == COURSE_PAGE_PATH:
            return httpx.Response(200, text="<html>Courses</html>")
        if request.url.path == SUBJECT_ATTENDANCE_PATH:
            return httpx.Response(200, json=[])
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        client.visit(COURSE_PAGE_PATH)
        result = fetch_subject_attendance(
            client, enco_subjectwise_student_id="999001"
        )

    assert result == []
    assert calls == [COURSE_PAGE_PATH, SUBJECT_ATTENDANCE_PATH]


def test_fetch_subject_attendance_5xx_raises_portal_down():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == COURSE_PAGE_PATH:
            return httpx.Response(200, text="ok")
        return httpx.Response(500, text="Server Error")

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(PortalDown) as exc_info,
    ):
        fetch_subject_attendance(client, enco_subjectwise_student_id="999001")
    assert "500" in str(exc_info.value)


def test_fetch_subject_attendance_redirect_raises_parse_error():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == COURSE_PAGE_PATH:
            return httpx.Response(200, text="ok")
        return httpx.Response(302, headers={"location": "/login.htm"})

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(ParseError) as exc_info,
    ):
        fetch_subject_attendance(client, enco_subjectwise_student_id="999001")
    assert "302" in str(exc_info.value)
