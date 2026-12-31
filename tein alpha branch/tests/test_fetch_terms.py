from typing import Any

import httpx
from core.schemas.session import PortalSession
from core.scrape.client import PortalClient
from core.scrape.fetch_terms import COURSE_PAGE_PATH, TERMS_PATH, fetch_terms


def _dummy_session() -> PortalSession:
    return PortalSession(cookies={"JSESSIONID": "dummy_cookie"})


def test_fetch_terms_calls_visit_then_get_json():
    expected_data: list[dict[str, Any]] = [
        {"terms": "<option value=1>", "semesterId": 1}
    ]

    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == COURSE_PAGE_PATH:
            return httpx.Response(200, text="<html><body>Course Page</body></html>")
        if request.url.path == TERMS_PATH:
            return httpx.Response(200, json=expected_data)
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        result = fetch_terms(client)

    assert result == expected_data
    assert calls == [COURSE_PAGE_PATH, TERMS_PATH]


def test_fetch_terms_does_not_revisit_if_already_visited():
    expected_data: list[dict[str, Any]] = [{"semesterId": 1}]
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == COURSE_PAGE_PATH:
            return httpx.Response(200, text="<html><body>Course Page</body></html>")
        if request.url.path == TERMS_PATH:
            return httpx.Response(200, json=expected_data)
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        # Pre-visit course page
        client.visit(COURSE_PAGE_PATH)
        assert calls == [COURSE_PAGE_PATH]

        # Call fetch_terms: should NOT visit course page again
        result = fetch_terms(client)
        assert result == expected_data
        assert calls == [COURSE_PAGE_PATH, TERMS_PATH]
