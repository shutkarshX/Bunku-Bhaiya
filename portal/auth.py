import time
import uuid

from .cache import _PORTAL_SESSION_CACHE
from .client import _login_direct_http
from .browser import _login_via_playwright
from .exceptions import PortalLoginError


def get_attendance(username, password):
    """Retrieve full attendance data for a student, attempting direct HTTP before browser automation."""
    total_start = time.perf_counter()

    # Fast path: Try 100% direct HTTP login first with 1 instant retry on connection drop
    for attempt in range(2):
        try:
            direct_result = _login_direct_http(username, password)
            if direct_result:
                details_token = uuid.uuid4().hex
                attendance_data = list(direct_result["attendance_data"])
                _PORTAL_SESSION_CACHE[details_token] = {
                    "storage_state": None,
                    "cookies": direct_result["cookies"],
                    "course_data": list(direct_result["course_data"]),
                    "profile_photo_url": direct_result["profile_photo_url"],
                    "attendance_subjects": attendance_data,
                    "attendance_params": direct_result.get("attendance_params", {}),
                    "http_session": direct_result.get("http_session"),
                }
                attendance_data[0]["_bunkmaster_subject_details_token"] = details_token
                print(f"[TIME] 100% DIRECT HTTP LOGIN COMPLETED IN {time.perf_counter() - total_start:.2f}s! (ZERO BROWSER)", flush=True)
                return attendance_data
            break
        except PortalLoginError:
            raise
        except Exception as e:
            print(f"[FAST API] Direct HTTP login attempt {attempt + 1} failed: {e}", flush=True)
            if attempt == 0:
                time.sleep(0.3)
                continue
            print("[FAST API] Falling back to Playwright headless browser...", flush=True)

    # Fallback path: Headless Playwright
    browser_result = _login_via_playwright(username, password)
    details_token = uuid.uuid4().hex
    attendance_data = list(browser_result["attendance_data"])
    _PORTAL_SESSION_CACHE[details_token] = {
        "storage_state": browser_result["storage_state"],
        "cookies": browser_result["cookies"],
        "course_data": list(browser_result["course_data"]),
        "profile_photo_url": browser_result["profile_photo_url"],
        "attendance_subjects": attendance_data,
        "attendance_params": browser_result.get("attendance_params", {}),
    }
    attendance_data[0]["_bunkmaster_subject_details_token"] = details_token
    print(f"[TIME] TOTAL BROWSER LOGIN TIME: {time.perf_counter() - total_start:.2f}s", flush=True)
    return attendance_data
