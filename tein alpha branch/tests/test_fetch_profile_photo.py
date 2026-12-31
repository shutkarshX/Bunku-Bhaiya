import httpx
import pytest
from core.schemas.errors import ParseError, PortalDown
from core.schemas.session import PortalSession
from core.scrape.client import PortalClient
from core.scrape.fetch_profile_photo import (
    CHECK_PROFILE_IMAGE_PATH,
    HOME_PAGE_PATH,
    PROFILE_IMAGE_PATH,
    fetch_profile_photo,
)


def _dummy_session() -> PortalSession:
    return PortalSession(cookies={"JSESSIONID": "dummy_cookie"})


def test_fetch_profile_photo_returns_bytes_when_present():
    jpeg_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIF_DUMMY"
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == HOME_PAGE_PATH:
            return httpx.Response(200, text="<html>Home</html>")
        if request.url.path == CHECK_PROFILE_IMAGE_PATH:
            return httpx.Response(200, json={"isImage": True})
        if request.url.path == PROFILE_IMAGE_PATH:
            return httpx.Response(200, content=jpeg_bytes)
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        result = fetch_profile_photo(client)

    assert result == jpeg_bytes
    assert calls == [HOME_PAGE_PATH, CHECK_PROFILE_IMAGE_PATH, PROFILE_IMAGE_PATH]


def test_fetch_profile_photo_returns_none_when_is_image_false():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == HOME_PAGE_PATH:
            return httpx.Response(200, text="<html>Home</html>")
        if request.url.path == CHECK_PROFILE_IMAGE_PATH:
            return httpx.Response(200, json={"isImage": False})
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with PortalClient(_dummy_session(), transport=transport) as client:
        result = fetch_profile_photo(client)

    assert result is None
    assert calls == [HOME_PAGE_PATH, CHECK_PROFILE_IMAGE_PATH]


def test_fetch_profile_photo_invalid_check_payload_raises_parse_error():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == HOME_PAGE_PATH:
            return httpx.Response(200, text="<html>Home</html>")
        if request.url.path == CHECK_PROFILE_IMAGE_PATH:
            return httpx.Response(200, json={"isImage": "yes"})
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(ParseError),
    ):
        fetch_profile_photo(client)


def test_fetch_profile_photo_5xx_raises_portal_down():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == HOME_PAGE_PATH:
            return httpx.Response(200, text="<html>Home</html>")
        return httpx.Response(500, text="Server Error")

    transport = httpx.MockTransport(handler)
    with (
        PortalClient(_dummy_session(), transport=transport) as client,
        pytest.raises(PortalDown),
    ):
        fetch_profile_photo(client)
