from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import re
import time
import urllib.parse
import urllib.request
from urllib.parse import urljoin

try:
    import requests
except ImportError:
    requests = None

from .cache import _get_portal_session, _PROFILE_PHOTO_CACHE
from .exceptions import PortalUnavailableError, PortalLoginError

NIET_BASE_URL = "https://nietcloud.niet.co.in"
DEFAULT_HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "X-Requested-With": "XMLHttpRequest",
    "Referer": "https://nietcloud.niet.co.in/home.htm",
}


def _extract_cookies_dict(page_or_storage):
    """Extract a simple {cookie_name: cookie_value} dictionary from Playwright page or storage_state."""
    if hasattr(page_or_storage, "context"):
        try:
            cookies = page_or_storage.context.cookies()
        except Exception:
            cookies = []
    elif isinstance(page_or_storage, dict):
        cookies = page_or_storage.get("cookies", [])
    elif isinstance(page_or_storage, list):
        cookies = page_or_storage
    else:
        return {}
    return {c["name"]: c["value"] for c in cookies if isinstance(c, dict) and "name" in c and "value" in c}


def _http_get_json(url, params=None, cookies=None, timeout=15, session=None):
    """Execute a fast direct HTTP GET request and return parsed JSON."""
    if requests is not None:
        try:
            client = session if session is not None else requests
            resp = client.get(
                url,
                params=params,
                cookies=cookies if session is None else None,
                headers=DEFAULT_HTTP_HEADERS,
                timeout=timeout,
                allow_redirects=False,
            )
            # Fast fail on login redirect (~30ms) instead of hanging or falling back to heavy browser
            if resp.status_code in (301, 302, 303, 307):
                loc = resp.headers.get("Location", "")
                if "login" in loc.lower() or "j_spring" in loc.lower() or "auth" in loc.lower():
                    raise PortalLoginError("College portal session expired.")
                resp = client.get(loc, cookies=cookies if session is None else None, headers=DEFAULT_HTTP_HEADERS, timeout=timeout)

            if resp.status_code in (401, 403):
                raise PortalLoginError("College portal session expired.")

            if resp.status_code == 200:
                first_chunk = resp.text[:300].lower()
                if "<html" in first_chunk and ("login" in first_chunk or "username" in first_chunk or "password" in first_chunk):
                    raise PortalLoginError("College portal session expired.")
                return resp.json()
            print(f"[FAST API] GET {url} returned HTTP {resp.status_code}", flush=True)
            return None
        except PortalLoginError:
            raise
        except Exception as e:
            print(f"[FAST API] requests.get error for {url}: {e}", flush=True)
            return None
    else:
        try:
            req_url = url
            if params:
                req_url += ("&" if "?" in req_url else "?") + urllib.parse.urlencode(params)
            req = urllib.request.Request(req_url, headers=DEFAULT_HTTP_HEADERS)
            if cookies:
                cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())
                req.add_header("Cookie", cookie_str)
            with urllib.request.urlopen(req, timeout=timeout) as response:
                if response.status == 200:
                    return json.loads(response.read().decode("utf-8"))
        except Exception as e:
            print(f"[FAST API] urllib.get error for {url}: {e}", flush=True)
            return None
    return None


def _http_get_raw(url, cookies=None, timeout=10, session=None):
    """Execute a fast direct HTTP GET request and return (bytes, content_type) with MIME sniffing."""
    headers = dict(DEFAULT_HTTP_HEADERS)
    headers["Accept"] = "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8"
    content = None
    content_type = None

    if session is not None:
        resp = session.get(url, headers=headers, timeout=timeout)
        if resp.status_code == 200:
            content = resp.content
            content_type = resp.headers.get("Content-Type", "")
        else:
            raise RuntimeError(f"HTTP {resp.status_code}")
    elif requests is not None:
        resp = requests.get(url, cookies=cookies or {}, headers=headers, timeout=timeout)
        if resp.status_code == 200:
            content = resp.content
            content_type = resp.headers.get("Content-Type", "")
        else:
            raise RuntimeError(f"HTTP {resp.status_code}")
    else:
        req = urllib.request.Request(url, headers=headers)
        if cookies:
            cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())
            req.add_header("Cookie", cookie_str)
        with urllib.request.urlopen(req, timeout=timeout) as response:
            content = response.read()
            content_type = response.headers.get("Content-Type", "")

    if not content or len(content) < 50:
        raise RuntimeError("Empty or invalid image payload")

    # Reject HTML error pages or redirects disguised as 200
    first_bytes = content[:100].lower()
    if b"<html" in first_bytes or b"<!doctype html" in first_bytes:
        raise RuntimeError("Server returned HTML text instead of image bytes")

    # Magic byte MIME sniffing to fix NIET ERP mislabeling JPEG/PNG as application/json
    if content.startswith(b"\xff\xd8\xff"):
        content_type = "image/jpeg"
    elif content.startswith(b"\x89PNG"):
        content_type = "image/png"
    elif content.startswith(b"GIF8"):
        content_type = "image/gif"
    elif not content_type or "json" in content_type or "text" in content_type:
        content_type = "image/png"

    return content, content_type


def _parse_term_option(j_array):
    """Parse active term attributes from stu_getTermsOfStudentForCourceFile.json."""
    if not isinstance(j_array, list) or not j_array:
        return None

    # Find the active semester (terms2Status is True)
    active = next(
        (item for item in j_array if isinstance(item, dict) and item.get("terms2Status") is True),
        None,
    )
    if not active:
        # Fallback to the latest semester in the list
        active = j_array[-1]

    if isinstance(active, dict):
        term_id = str(active.get("semesterId") or "")
        label = str(active.get("terms2Name") or "")
        capacity = str(active.get("batchsemesterCapacity") or "")
        student_ids = str(active.get("subjectwiseStudentIds") or "")
        batch_ids = str(active.get("subejctwiseBatchIds") or "")

        if not term_id or not student_ids or not batch_ids:
            print("[FAST API] Active term is missing required batch IDs; will use browser fallback.", flush=True)
            return None

        print(f"[FAST API] Selected active term: {label} (ID: {term_id}, capacity: {capacity})", flush=True)
        return {
            "term_id": term_id,
            "label": label,
            "batchsemestercapacity": capacity,
            "subjectwisestudentids": student_ids,
            "subejctwisebatchids": batch_ids,
        }

    return None





def _login_direct_http(username, password):
    """Attempt pure direct HTTP login via Spring Security check in ~1s (zero browser)."""
    if requests is None:
        return None

    try:
        t_start = time.perf_counter()
        session = requests.Session()
        session.headers.update(DEFAULT_HTTP_HEADERS)
        session.headers["Origin"] = NIET_BASE_URL
        session.headers["Referer"] = f"{NIET_BASE_URL}/login.htm"

        # 1. GET login.htm to establish initial JSESSIONID and device cookies
        print("[FAST API] Attempting 100% direct HTTP login...", flush=True)
        resp_login = session.get(f"{NIET_BASE_URL}/login.htm", timeout=8)
        if resp_login.status_code != 200:
            print(f"[FAST API] login.htm returned HTTP {resp_login.status_code}", flush=True)
            return None

        # 2. POST credentials to j_spring_security_check
        login_data = {
            "j_username": username,
            "j_password": password,
        }
        resp_auth = session.post(
            f"{NIET_BASE_URL}/j_spring_security_check",
            data=login_data,
            timeout=10,
            allow_redirects=True,
        )

        final_url = resp_auth.url.rstrip("/")
        if "login_error" in final_url.lower() or "error=true" in final_url.lower():
            print(f"[FAST API] Direct login returned invalid credentials (URL: {final_url})", flush=True)
            raise PortalLoginError("Invalid username or password.")

        if not (final_url.endswith("/home.htm") or "/home.htm" in final_url):
            print(f"[FAST API] Direct login did not reach home.htm (final URL: {final_url})", flush=True)
            return None

        print(f"[FAST API] Direct HTTP login SUCCESSFUL in {time.perf_counter() - t_start:.2f}s! Landed on {final_url}", flush=True)

        # 3. Direct Profile Photo API endpoint
        jsessionid = session.cookies.get("JSESSIONID")
        photo_match = re.search(r'src=["\']([^"\']*getStudentProfileImageById[^"\']*)["\']', resp_auth.text, re.IGNORECASE)
        if not photo_match:
            photo_match = re.search(r'<div[^>]*id=["\']header-picture["\'][^>]*>\s*<img[^>]*src=["\']([^"\']+)["\']', resp_auth.text, re.IGNORECASE)
        if not photo_match:
            photo_match = re.search(r'id=["\']studentProfilePhoto["\'][^>]*src=["\']([^"\']+)["\']', resp_auth.text, re.IGNORECASE)

        if photo_match:
            profile_photo_url = urljoin(NIET_BASE_URL, photo_match.group(1))
        elif jsessionid:
            profile_photo_url = f"{NIET_BASE_URL}/restApi/getStudentProfileImageById.png?ddd={jsessionid}"
        else:
            profile_photo_url = f"{NIET_BASE_URL}/getStudentProfileImage.json"
        print("[FAST API] Profile photo endpoint:", profile_photo_url, flush=True)

        # 4. Visit studentCourses.htm to initialize course module session
        session.headers["Referer"] = f"{NIET_BASE_URL}/home.htm"
        sc_resp = session.get(f"{NIET_BASE_URL}/studentCourses.htm", timeout=8)
        print(f"[FAST API] studentCourses.htm status: {sc_resp.status_code}", flush=True)

        # 5. Fetch terms to extract student batch IDs and current termId
        session.headers["Referer"] = f"{NIET_BASE_URL}/studentCourses.htm"
        term_info = None
        try:
            terms_resp = session.get(f"{NIET_BASE_URL}/stu_getTermsOfStudentForCourceFile.json", timeout=8)
            if terms_resp.status_code == 200:
                term_info = _parse_term_option(terms_resp.json())
                if term_info:
                    print(f"[FAST API] Parsed term: termId={term_info['term_id']}, capacity={term_info['batchsemestercapacity']}", flush=True)
                else:
                    print("[FAST API] Could not parse term from terms_resp JSON", flush=True)
            else:
                print(f"[FAST API] terms_resp returned HTTP {terms_resp.status_code}", flush=True)
        except Exception as e:
            print(f"[FAST API] Failed to fetch/parse terms: {e}", flush=True)

        # 6. Fetch course list and attendance list with dynamic query parameters
        if term_info:
            course_params = {
                "termId": term_info["term_id"],
                "batchsemestercapacity": term_info["batchsemestercapacity"],
                "subejctwiseBatchIds": term_info["subejctwisebatchids"],
                "subjectwisestudentids": term_info["subjectwisestudentids"],
            }
            attendance_params = {
                "batchsemestercapacity": term_info["batchsemestercapacity"],
                "subejctwiseBatchIds": term_info["subejctwisebatchids"],
                "subjectwisestudentids": term_info["subjectwisestudentids"],
            }
            c_resp = session.get(f"{NIET_BASE_URL}/stu_getStudentBatchCourseList.json", params=course_params, timeout=8)
            a_resp = session.get(f"{NIET_BASE_URL}/stu_getStudentBatchCourseAttendanceList.json", params=attendance_params, timeout=8)
        else:
            attendance_params = {}
            c_resp = session.get(f"{NIET_BASE_URL}/stu_getStudentBatchCourseList.json", timeout=8)
            a_resp = session.get(f"{NIET_BASE_URL}/stu_getStudentBatchCourseAttendanceList.json", timeout=8)

        if a_resp.status_code == 200:
            try:
                attendance_data = a_resp.json()
            except Exception as e:
                print(f"[FAST API] Failed to parse attendance_data JSON: {e}", flush=True)
                attendance_data = None

            course_data = []
            if c_resp.status_code == 200:
                try:
                    course_data = c_resp.json()
                except Exception:
                    course_data = []

            if isinstance(attendance_data, list) and attendance_data:
                final_courses = course_data if (isinstance(course_data, list) and course_data) else attendance_data
                cookies_dict = session.cookies.get_dict()
                elapsed = time.perf_counter() - t_start

                print(f"[FAST API] Attendance records count: {len(attendance_data)}", flush=True)
                for idx, subj in enumerate(attendance_data[:3]):
                    print(f"  [{idx}] {subj.get('subjectName')}: attended={subj.get('attendedLecture')}, absent={subj.get('absentLecture')}, total={subj.get('totalLecture')}", flush=True)

                print(f"[FAST API] 🚀 ZERO BROWSER: Captured {len(attendance_data)} subjects in {elapsed:.2f}s! 🚀", flush=True)
                return {
                    "attendance_data": attendance_data,
                    "course_data": final_courses,
                    "profile_photo_url": profile_photo_url,
                    "cookies": cookies_dict,
                    "attendance_params": attendance_params,
                    "http_session": session,
                }

            else:
                print(f"[FAST API] Fallback triggered: attendance_data len={len(attendance_data) if isinstance(attendance_data, list) else 0}", flush=True)
        else:
            print(f"[FAST API] Non-200 response from attendance API: a_resp={a_resp.status_code}", flush=True)



    except PortalLoginError:
        raise
    except Exception as e:
        print("[FAST API] Direct HTTP login exception:", e, flush=True)

    return None


def _fetch_single_subject_http(encrypted_id, index, course_data, cookies, session=None):
    """Fetch attendance records for one subject via direct HTTP."""
    url = f"{NIET_BASE_URL}/stu_getSubjectWiseStudentAttendance.json"
    records = _http_get_json(
        url,
        params={"encoSubjectwiseStudentId": encrypted_id},
        cookies=cookies,
        timeout=15,
        session=session,
    )
    if not isinstance(records, list):
        records = []

    subject_name = f"Subject {index}"
    for course in course_data:
        if course.get("encoSubjectwiseStudentId") == encrypted_id:
            subject_name = (
                course.get("subjectName")
                or course.get("courseName")
                or course.get("subjectCode")
                or subject_name
            )
            break

    columns = []
    for record in records:
        if isinstance(record, dict):
            for key in record.keys():
                if key not in columns:
                    columns.append(key)

    return {
        "index": index,
        "subject_name": subject_name,
        "subject_id": encrypted_id,
        "records": records,
        "columns": columns,
    }


def _fetch_subject_details_http(cookies, course_data):
    """Fetch all subjects' attendance in parallel using direct HTTP threads."""
    subject_ids = []
    for course in course_data:
        encrypted_id = course.get("encoSubjectwiseStudentId")
        if encrypted_id and encrypted_id not in subject_ids:
            subject_ids.append(encrypted_id)

    if not subject_ids:
        raise PortalUnavailableError(
            "The course data did not contain subject attendance IDs."
        )

    print(f"[FAST API] Loading subject-wise attendance across {len(subject_ids)} subjects in parallel...", flush=True)
    results = []
    worker_count = min(len(subject_ids), 6)
    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        future_to_idx = {
            executor.submit(_fetch_single_subject_http, enc_id, idx, course_data, cookies): idx
            for idx, enc_id in enumerate(subject_ids, start=1)
        }
        for future in as_completed(future_to_idx):
            try:
                res = future.result()
                if res:
                    results.append(res)
            except Exception as e:
                print(f"[FAST API] Worker error fetching subject: {e}", flush=True)

    results.sort(key=lambda item: item["index"])
    for item in results:
        item.pop("index", None)

    return results


def get_profile_photo_response(details_token):
    """Return the cached authenticated NIET profile photo for this session."""
    portal_session = _get_portal_session(details_token)
    if not portal_session:
        raise PortalUnavailableError(
            "The saved portal session is no longer available."
        )

    cached = _PROFILE_PHOTO_CACHE.get(details_token)
    if cached:
        return cached

    photo_url = portal_session.get("profile_photo_url")
    if not photo_url:
        raise PortalUnavailableError(
            "No student profile photo is available."
        )

    cookies = portal_session.get("cookies")
    http_session = portal_session.get("http_session")
    if not cookies and portal_session.get("storage_state"):
        cookies = _extract_cookies_dict(portal_session["storage_state"])

    # Fast path: Direct HTTP request (takes ~30ms, zero browser overhead)
    if http_session or cookies:
        try:
            result = _http_get_raw(photo_url, cookies=cookies, timeout=10, session=http_session)
            _PROFILE_PHOTO_CACHE[details_token] = result
            print(f"[FAST API] Profile photo retrieved via direct HTTP in ~30ms ({result[1]}, {len(result[0])} bytes).", flush=True)
            return result
        except Exception as e:
            print("Direct HTTP photo fetch warning:", e, flush=True)
            # If the payload was empty or rejected HTML error, student has no photo on portal
            if "Empty or invalid" in str(e) or "HTML" in str(e):
                raise PortalUnavailableError("No student profile photo is available.")

    from .browser import _fetch_profile_photo_browser
    return _fetch_profile_photo_browser(portal_session, photo_url, details_token)


def refresh_portal_attendance(details_token):
    """Fetch live attendance directly from NIET ERP in ~150ms using existing session cookies."""
    portal_session = _get_portal_session(details_token)
    if not portal_session:
        raise PortalLoginError("Portal session expired. Please sign in again.")

    cookies = portal_session.get("cookies")
    if not cookies and portal_session.get("storage_state"):
        cookies = _extract_cookies_dict(portal_session["storage_state"])

    if not cookies:
        raise PortalLoginError("Portal session cookies not found. Please sign in again.")

    params = portal_session.get("attendance_params", {})

    if requests is None:
        raise PortalUnavailableError("Requests library not available.")

    try:
        session = requests.Session()
        session.headers.update(DEFAULT_HTTP_HEADERS)
        session.headers["Origin"] = NIET_BASE_URL
        session.headers["Referer"] = f"{NIET_BASE_URL}/studentCourses.htm"
        session.cookies.update(cookies)

        url = f"{NIET_BASE_URL}/stu_getStudentBatchCourseAttendanceList.json"
        resp = session.get(url, params=params, timeout=8, allow_redirects=True)
    except Exception as e:
        raise PortalUnavailableError(f"Could not connect to NIET portal: {e}")

    if resp.status_code != 200 or "login" in resp.url.lower() or "auth" in resp.url.lower():
        raise PortalLoginError("College portal session has expired. Please sign in again.")

    try:
        data = resp.json()
    except Exception as e:
        first_chunk = (resp.text or "")[:300].lower()
        if "<html" in first_chunk or "<!doctype" in first_chunk:
            raise PortalLoginError("College portal session has expired. Please sign in again.")
        raise PortalUnavailableError(f"Invalid response from NIET attendance API: {e}")

    if not isinstance(data, list) or not data:
        raise PortalUnavailableError("No attendance records returned by portal.")

    data[0]["_bunkmaster_subject_details_token"] = details_token

    # Update cookies and cached attendance subjects
    portal_session["cookies"].update(session.cookies.get_dict())
    portal_session["attendance_subjects"] = data

    # Clear cached single subject logs and date attendance caches so subsequent clicks get fresh data
    from .cache import _SINGLE_SUBJECT_CACHE, _SUBJECT_CACHE, _SUBJECT_DETAILS_CACHE, _TODAY_ATTENDANCE_CACHE, _SCHEDULE_CACHE
    _SUBJECT_DETAILS_CACHE.pop(details_token, None)
    for cache in (_SUBJECT_CACHE, _SINGLE_SUBJECT_CACHE, _TODAY_ATTENDANCE_CACHE, _SCHEDULE_CACHE):
        for key in list(cache):
            if isinstance(key, tuple) and key and key[0] == details_token:
                cache.pop(key, None)

    return data

