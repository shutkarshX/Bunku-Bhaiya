import time
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright

from .cache import _PROFILE_PHOTO_CACHE
from .client import (
    NIET_BASE_URL,
    _extract_cookies_dict,
    _http_get_json,
)
from .exceptions import PortalUnavailableError, PortalLoginError


def _extract_profile_photo_url(page):
    """Return the authenticated student's profile photo endpoint without blocking login."""
    try:
        # Check header-picture first (official Juno ERP navbar)
        header_img = page.locator("#header-picture img")
        if header_img.count() > 0:
            src = header_img.get_attribute("src", timeout=1500)
            if src:
                return urljoin(page.url, src)

        # Fallback to widget studentProfilePhoto
        photo = page.locator("#studentProfilePhoto")
        if photo.count() > 0:
            src = photo.get_attribute("src", timeout=1500)
            if src:
                return urljoin(page.url, src)

        # Fallback to direct REST API with session cookie
        cookies = {c["name"]: c["value"] for c in page.context.cookies() if "name" in c and "value" in c}
        jsessionid = cookies.get("JSESSIONID")
        if jsessionid:
            return f"https://nietcloud.niet.co.in/restApi/getStudentProfileImageById.png?ddd={jsessionid}"
    except Exception as e:
        print("Could not read student profile photo (non-fatal):", e, flush=True)

    return None


def _fetch_profile_photo_browser(portal_session, photo_url, details_token):
    """Fallback: fetch profile photo using a headless browser context."""
    with sync_playwright() as p:
        browser = None
        try:
            browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
            context = browser.new_context(
                storage_state=portal_session["storage_state"]
            )
            response = context.request.get(photo_url, timeout=10000)
            if not response.ok:
                raise PortalUnavailableError(
                    f"NIET profile photo returned HTTP {response.status}."
                )

            result = (
                response.body(),
                response.headers.get("content-type", "image/png"),
            )
            _PROFILE_PHOTO_CACHE[details_token] = result
            return result
        except PortalUnavailableError:
            raise
        except Exception as e:
            print("Could not fetch NIET profile photo:", e, flush=True)
            raise PortalUnavailableError(
                "The NIET profile photo could not be loaded."
            )
        finally:
            if browser is not None:
                try:
                    browser.close()
                except Exception as e:
                    print("Browser cleanup warning:", e, flush=True)


def _fetch_subject_details(page, course_data):
    """Fetch and normalize each subject's raw attendance response once via Playwright."""
    subject_ids = []

    for course in course_data:
        encrypted_id = course.get("encoSubjectwiseStudentId")
        if encrypted_id and encrypted_id not in subject_ids:
            subject_ids.append(encrypted_id)

    if not subject_ids:
        raise PortalUnavailableError(
            "The course data did not contain subject attendance IDs."
        )

    subject_details = []

    print(
        "Loading subject-wise attendance across",
        len(subject_ids),
        "subjects...",
        flush=True,
    )

    for index, encrypted_id in enumerate(subject_ids, start=1):
        try:
            response = page.request.get(
                "https://nietcloud.niet.co.in/"
                "stu_getSubjectWiseStudentAttendance.json",
                params={"encoSubjectwiseStudentId": encrypted_id},
                timeout=20000,
            )

            if not response.ok:
                print(f"Warning: HTTP {response.status} for subject {index}, retrying...", flush=True)
                page.wait_for_timeout(500)
                response = page.request.get(
                    "https://nietcloud.niet.co.in/"
                    "stu_getSubjectWiseStudentAttendance.json",
                    params={"encoSubjectwiseStudentId": encrypted_id},
                    timeout=20000,
                )

            records = response.json() if response.ok else []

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

            subject_details.append({
                "subject_name": subject_name,
                "subject_id": encrypted_id,
                "records": records,
                "columns": columns,
            })

        except Exception as e:
            print(
                f"Could not retrieve subject attendance for subject "
                f"{index}: {e}",
                flush=True,
            )
            raise PortalUnavailableError(
                "The portal did not return subject attendance data for all subjects."
            )

    return subject_details


def _login_via_playwright(username, password):
    """Fallback: perform login using headless Chromium browser automation."""
    total_start = time.perf_counter()
    attendance_data = []
    course_data = []

    with sync_playwright() as p:
        browser = None
        try:
            browser = p.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
            )
            page = browser.new_page()

            # Speed optimization: block heavy images, media, fonts, and external trackers
            def _block_unneeded_resources(route):
                url = route.request.url.lower()
                if (
                    route.request.resource_type in {"image", "media", "font"}
                    or "google-analytics" in url
                    or "doubleclick" in url
                    or "playstore" in url
                ):
                    route.abort()
                else:
                    route.continue_()

            page.route("**/*", _block_unneeded_resources)

            # Open login page
            try:
                page.goto(
                    f"{NIET_BASE_URL}/login.htm",
                    wait_until="domcontentloaded",
                    timeout=15000,
                )
            except Exception as e:
                print("Could not reach the college portal:", e, flush=True)
                raise PortalUnavailableError("The NIET college portal is currently unreachable.")

            # Login
            try:
                username_input = page.locator("#j_username")
                password_input = page.locator("#password-1")

                username_input.wait_for(state="visible", timeout=10000)
                password_input.wait_for(state="visible", timeout=5000)

                username_input.fill(username)
                password_input.fill(password)
                page.locator("button[type='submit']").click()
            except Exception as e:
                print("Could not use the expected NIET login form:", e, flush=True)
                raise PortalUnavailableError("The NIET login page did not expose the expected login form.")

            # Fast polling for home.htm
            t_submit = time.perf_counter()
            print("[TIME] Submit clicked. Waiting for login navigation...", flush=True)

            login_ok = False
            for _ in range(28):  # 28 * 250ms = 7s max
                page.wait_for_timeout(250)
                cur_url = page.url.rstrip("/")
                if cur_url.endswith("/home.htm") or "/home.htm" in cur_url or page.locator("#studentProfilePhoto").count() > 0:
                    login_ok = True
                    break

            current_url = page.url.rstrip("/")
            print(f"[TIME] Login navigation completed in {time.perf_counter() - t_submit:.2f}s (URL: {current_url})", flush=True)

            if not login_ok and not current_url.endswith("/home.htm") and "/home.htm" not in current_url:
                print("NIET login failed. Current URL:", page.url, flush=True)
                if "nietcloud.niet.co.in" not in current_url:
                    raise PortalUnavailableError("The NIET portal became unreachable.")
                raise PortalLoginError("The NIET portal was reached, but login was not successful.")

            profile_photo_url = _extract_profile_photo_url(page)
            cookies = _extract_cookies_dict(page)
            storage_state = page.context.storage_state()
            attendance_params = {}

            # Listener for responses
            def handle_request(req):
                if any(x in req.url for x in [".htm", ".json", "pid", "student", "course", "attendance", "batch"]):
                    print(f"[BROWSER REQ] {req.method} {req.url}", flush=True)

            page.on("request", handle_request)

            def handle_response(response):
                try:
                    if any(x in response.url for x in [".htm", ".json", "pid", "student", "course", "attendance", "batch"]):
                        print(f"[BROWSER RESP] {response.status} {response.url}", flush=True)

                    if "stu_getTermsOfStudentForCourceFile.json" in response.url:
                        try:
                            print(f"[BROWSER TERMS RESP] {response.text()[:400]}", flush=True)
                        except Exception:
                            pass

                    if "stu_getStudentBatchCourseAttendanceList.json" in response.url:
                        from urllib.parse import urlparse, parse_qs
                        try:
                            parsed_qs = parse_qs(urlparse(response.url).query)
                            for k, v in parsed_qs.items():
                                attendance_params[k] = v[0]
                        except Exception:
                            pass
                        data = response.json()
                        if isinstance(data, list):
                            attendance_data.clear()
                            attendance_data.extend(data)
                            print("[FAST API] Captured", len(attendance_data), "subjects via listener", flush=True)

                    elif "stu_getStudentBatchCourseList.json" in response.url:
                        data = response.json()
                        if isinstance(data, list):
                            course_data.clear()
                            course_data.extend(data)
                            print("[FAST API] Captured", len(course_data), "courses via listener", flush=True)
                except Exception as e:
                    print("Could not read portal response:", e, flush=True)

            page.on("response", handle_response)

            # Open Academic Functions
            try:
                academic = page.locator('a[pid="20009"]')
                academic.wait_for(state="visible", timeout=8000)
                academic.click()
                print("[TIME] Clicked Academic Functions (pid=20009)", flush=True)
            except Exception as e:
                print("[TIME] Academic Functions selector not found, navigating directly:", e, flush=True)
                try:
                    page.goto(f"{NIET_BASE_URL}/studentCourses.htm", wait_until="domcontentloaded", timeout=8000)
                except Exception:
                    pass

            # Open Courses
            try:
                courses = page.locator('a[pid="24732"]')
                if courses.count() > 0 or not ("/studentCourses.htm" in page.url):
                    courses.wait_for(state="visible", timeout=8000)
                    courses.click()
                    print("[TIME] Clicked Courses (pid=24732)", flush=True)
            except Exception as e:
                print("[TIME] Courses selector warning:", e, flush=True)

            try:
                page.wait_for_url("**/studentCourses.htm", timeout=8000)
            except Exception:
                pass

            # Open Attendance. This triggers the aggregate attendance request.
            try:
                attendance_button = page.locator('button[data-tab="attendanceTab"]')
                attendance_button.wait_for(state="visible", timeout=10000)
                attendance_button.click()
                print("[TIME] Clicked attendance tab", flush=True)
            except Exception as e:
                print("[TIME] Attendance tab click error:", e, flush=True)

            deadline = time.perf_counter() + 10
            while (not attendance_data or not course_data) and time.perf_counter() < deadline:
                page.wait_for_timeout(50)

            if not course_data:
                try:
                    r = page.request.get(f"{NIET_BASE_URL}/stu_getStudentBatchCourseList.json", timeout=5000)
                    if r.ok:
                        data = r.json()
                        if isinstance(data, list) and data:
                            course_data.extend(data)
                            print("[FAST API] Captured course_data via page.request fallback", flush=True)
                except Exception as e:
                    print("Fallback course_data via page.request failed:", e, flush=True)

            if not attendance_data:
                try:
                    r = page.request.get(f"{NIET_BASE_URL}/stu_getStudentBatchCourseAttendanceList.json", timeout=5000)
                    if r.ok:
                        data = r.json()
                        if isinstance(data, list) and data:
                            attendance_data.extend(data)
                            print("[FAST API] Captured attendance_data via page.request fallback", flush=True)
                except Exception as e:
                    print("Fallback attendance_data via page.request failed:", e, flush=True)

            # Close browser immediately
            try:
                browser.close()
                browser = None
                print("[TIME] Browser closed immediately.", flush=True)
            except Exception:
                pass

            if not attendance_data:
                raise PortalUnavailableError("The attendance data could not be retrieved from the NIET portal.")

            if not course_data:
                raise PortalUnavailableError("The course data could not be retrieved from the NIET portal.")

            return {
                "attendance_data": attendance_data,
                "course_data": course_data,
                "profile_photo_url": profile_photo_url,
                "cookies": cookies,
                "storage_state": storage_state,
                "attendance_params": attendance_params,
            }
        except (PortalUnavailableError, PortalLoginError):
            raise
        except Exception as e:
            print("Unexpected portal error in browser login:", e, flush=True)
            raise PortalUnavailableError("The NIET portal is currently unavailable.")
        finally:
            if browser is not None:
                try:
                    browser.close()
                except Exception:
                    pass
