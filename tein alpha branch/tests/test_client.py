import httpx
import pytest
from core.schemas.errors import ParseError, PortalDown
from core.schemas.session import PortalSession
from core.scrape.client import PortalClient


def _dummy_session() -> PortalSession:
    return PortalSession(cookies={"JSESSIONID": "dummy_cookie"})


def test_visit_makes_single_request_when_called_twice():
    call_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        if request.url.path == "/studentCourses.htm":
            call_count += 1
            return httpx.Response(200, text="<html><body>ok</body></html>")
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        client.visit("/studentCourses.htm")
        client.visit("/studentCourses.htm")

    assert call_count == 1
    assert "/studentCourses.htm" in client.visited_pages


def test_visit_redirect_raises_parse_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"location": "/login.htm"})

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(ParseError) as exc_info,
    ):
        client.visit("/studentCourses.htm")
    assert "302" in str(exc_info.value)


def test_visit_5xx_raises_portal_down():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="Internal Server Error")

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(PortalDown) as exc_info,
    ):
        client.visit("/studentCourses.htm")
    assert "500" in str(exc_info.value)


def test_visit_timeout_raises_portal_down():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Connection timed out")

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(PortalDown) as exc_info,
    ):
        client.visit("/studentCourses.htm")
    assert "Failed to connect to NIET portal" in str(exc_info.value)


def test_get_json_success():
    expected_data = [{"item": "value"}]

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/test.json"
        assert request.url.query.decode() == "key=val"
        return httpx.Response(200, json=expected_data)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        data = client.get_json("/test.json", params={"key": "val"})
    assert data == expected_data


def test_get_json_non_json_raises_parse_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html><body>not json</body></html>")

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(ParseError) as exc_info,
    ):
        client.get_json("/test.json")
    assert "not valid JSON" in str(exc_info.value)


def test_get_bytes_success():
    jpeg_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIF"

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/photo.png"
        return httpx.Response(200, content=jpeg_bytes)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        data = client.get_bytes("/photo.png")
    assert data == jpeg_bytes


def test_get_bytes_empty_or_html_raises_parse_error():
    def handler_empty(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"")

    def handler_html(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html><body>Login</body></html>")

    with (
        PortalClient(_dummy_session(), transport=httpx.MockTransport(handler_empty)) as client,
        pytest.raises(ParseError),
    ):
        client.get_bytes("/photo.png")

    with (
        PortalClient(_dummy_session(), transport=httpx.MockTransport(handler_html)) as client,
        pytest.raises(ParseError),
    ):
        client.get_bytes("/photo.png")
