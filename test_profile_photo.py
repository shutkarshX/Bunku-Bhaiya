import unittest
from unittest.mock import patch, MagicMock

from app import app
from portal.client import _http_get_raw, get_profile_photo_response
from portal.cache import _PORTAL_SESSION_CACHE, _PROFILE_PHOTO_CACHE, clear_portal_session
from portal.exceptions import PortalUnavailableError


class TestProfilePhoto(unittest.TestCase):
    def setUp(self):
        self.app = app
        self.client = self.app.test_client()
        self.client.testing = True
        self.token = "test_token_photo_999"
        clear_portal_session(self.token)

    def tearDown(self):
        clear_portal_session(self.token)

    def test_http_get_raw_mime_sniffing_jpeg(self):
        """Verify JPEG magic bytes are sniffed even if server sends application/json."""
        jpeg_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"A" * 100
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.content = jpeg_bytes
        mock_resp.headers = {"Content-Type": "application/json"}

        with patch("requests.get", return_value=mock_resp):
            content, mime = _http_get_raw("https://nietcloud.niet.co.in/test.jpg")
            self.assertEqual(content, jpeg_bytes)
            self.assertEqual(mime, "image/jpeg")

    def test_http_get_raw_mime_sniffing_png(self):
        """Verify PNG magic bytes are sniffed correctly."""
        png_bytes = b"\x89PNG\r\n\x1a\n" + b"B" * 100
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.content = png_bytes
        mock_resp.headers = {"Content-Type": "text/plain"}

        with patch("requests.get", return_value=mock_resp):
            content, mime = _http_get_raw("https://nietcloud.niet.co.in/test.png")
            self.assertEqual(content, png_bytes)
            self.assertEqual(mime, "image/png")

    def test_http_get_raw_rejects_html_redirect_and_empty(self):
        """Verify HTML redirects or empty responses are rejected as invalid."""
        mock_html = MagicMock()
        mock_html.status_code = 200
        mock_html.content = b"<!DOCTYPE html><html><body>Login required</body></html>"
        mock_html.headers = {"Content-Type": "text/html"}

        with patch("requests.get", return_value=mock_html):
            with self.assertRaises(RuntimeError):
                _http_get_raw("https://nietcloud.niet.co.in/fake_photo.jpg")

        mock_empty = MagicMock()
        mock_empty.status_code = 200
        mock_empty.content = b""
        mock_empty.headers = {"Content-Type": "image/png"}

        with patch("requests.get", return_value=mock_empty):
            with self.assertRaises(RuntimeError):
                _http_get_raw("https://nietcloud.niet.co.in/empty.png")

    def test_profile_photo_route_fallback_for_students_without_photo(self):
        """Verify /profile-photo cleanly serves default SVG avatar when student has no photo."""
        with self.client.session_transaction() as sess:
            sess["attendance_data"] = {
                "subjects": [
                    {
                        "name": "Maths",
                        "_bunkmaster_subject_details_token": self.token
                    }
                ]
            }

        _PORTAL_SESSION_CACHE[self.token] = {
            "profile_photo_url": None,
            "cookies": {},
            "storage_state": None,
        }

        resp = self.client.get("/profile-photo")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("image/svg+xml", resp.content_type)
        self.assertEqual(resp.headers.get("X-Avatar-Type"), "default")
        self.assertIn(b"<svg", resp.data)

    def test_profile_photo_route_serves_valid_photo(self):
        """Verify /profile-photo serves valid image bytes and photo header."""
        with self.client.session_transaction() as sess:
            sess["attendance_data"] = {
                "subjects": [
                    {
                        "name": "Maths",
                        "_bunkmaster_subject_details_token": self.token
                    }
                ]
            }

        valid_jpeg = b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"X" * 150
        _PORTAL_SESSION_CACHE[self.token] = {
            "profile_photo_url": "https://nietcloud.niet.co.in/restApi/getStudentProfileImageById.png?ddd=abc",
            "cookies": {"JSESSIONID": "abc"},
            "storage_state": None,
        }
        _PROFILE_PHOTO_CACHE[self.token] = (valid_jpeg, "image/jpeg")

        resp = self.client.get("/profile-photo")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.content_type, "image/jpeg")
        self.assertEqual(resp.headers.get("X-Avatar-Type"), "photo")
        self.assertEqual(resp.data, valid_jpeg)


if __name__ == "__main__":
    unittest.main()
