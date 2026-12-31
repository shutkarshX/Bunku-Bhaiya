from typing import Any

import httpx
from core.schemas.session import PortalSession
from core.scrape.client import PortalClient
from core.scrape.fetch_attendance import (
    ATTENDANCE_PATH,
    COURSE_PAGE_PATH,
    fetch_attendance,
)


def _dummy_session() -> PortalSession:
    return PortalSession(cookies={"JSESSIONID": "dummy_cookie"})


def test_fetch_attendance_calls_visit_and_passes_params():
    expected_data: list[dict[str, Any]] = [
        {"subjectName": "Math", "attendedLecture": 10, "absentLecture": 2}
    ]

    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == COURSE_PAGE_PATH:
            return httpx.Response(200, text="<html><body>Course Page</body></html>")
        if request.url.path == ATTENDANCE_PATH:
            assert request.url.params["batchsemestercapacity"] == "1209"
            assert request.url.params["subejctwiseBatchIds"] == "14254,14258"
            assert request.url.params["subjectwisestudentids"] == "915119,915120"
            return httpx.Response(200, json=expected_data)
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        result = fetch_attendance(
            client,
            capacity="1209",
            batch_ids="14254,14258",
            student_ids="915119,915120",
        )

    assert result == expected_data
    assert calls == [COURSE_PAGE_PATH, ATTENDANCE_PATH]


def test_fetch_attendance_does_not_revisit_if_already_visited():
    expected_data: list[dict[str, Any]] = [{"subjectName": "Math"}]
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == COURSE_PAGE_PATH:
            return httpx.Response(200, text="<html>ok</html>")
        if request.url.path == ATTENDANCE_PATH:
            return httpx.Response(200, json=expected_data)
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        # Pre-visit course page (e.g. from fetch_terms earlier in the session)
        client.visit(COURSE_PAGE_PATH)
        assert calls == [COURSE_PAGE_PATH]

        # Call fetch_attendance: should NOT reload course page
        result = fetch_attendance(
            client,
            capacity="1209",
            batch_ids="14254",
            student_ids="915119",
        )
        assert result == expected_data
        assert calls == [COURSE_PAGE_PATH, ATTENDANCE_PATH]
