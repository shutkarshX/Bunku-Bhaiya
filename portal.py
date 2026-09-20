from datetime import date, datetime
import time
import uuid
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright

from academic_calendar import is_teaching_day


class PortalUnavailableError(Exception):
    """The NIET portal could not be reached or loaded."""
    pass


class PortalLoginError(Exception):
    """The NIET portal was reachable but login failed."""
    pass


# Raw subject-wise attendance responses are kept server-side so the Flask
# cookie session does not have to carry hundreds of attendance records.
_SUBJECT_DETAILS_CACHE = {}
_PORTAL_SESSION_CACHE = {}


def get_subject_details(details_token):
    """Return cached raw subject-wise attendance details for a token."""
    if not details_token:
        return []
    return _SUBJECT_DETAILS_CACHE.get(details_token, [])


def _get_portal_session(details_token):
    """Return the short-lived authenticated portal state for a token."""
    return _PORTAL_SESSION_CACHE.get(details_token)

def clear_portal_session(details_token):
    """Discard all server-side portal state for a planner token."""
    if not details_token:
        return

    _SUBJECT_DETAILS_CACHE.pop(details_token, None)
    _PORTAL_SESSION_CACHE.pop(details_token, None)


def get_portal_profile(details_token):
    """Return lightweight profile data kept with the authenticated portal session."""
    portal_session = _get_portal_session(details_token)
    if not portal_session:
        return {}
    return {
        "photo_url": portal_session.get("profile_photo_url")
    }


def _inspect_profile_assets(page):
    """Print logged-in portal assets that may contain the student profile photo.

    This is intentionally diagnostic: the NIET portal's profile image source is
    not yet known, so we inspect DOM, CSS backgrounds, and image-like network
    requests without changing the attendance flow.
    """
    print("\n========== NIET PROFILE ASSET DIAGNOSTIC ==========")

    try:
        images = page.locator("img").evaluate_all(
            """imgs => imgs.map((img, index) => ({
                index,
                src: img.currentSrc || img.src || "",
                alt: img.alt || "",
                id: img.id || "",
                className: typeof img.className === "string" ? img.className : "",
                title: img.title || "",
                width: img.naturalWidth || 0,
                height: img.naturalHeight || 0
            }))"""
        )
        print("IMG ELEMENTS:", len(images))
        for item in images:
            print("IMG:", item)
    except Exception as e:
        print("IMG inspection failed:", e)

    try:
        backgrounds = page.locator("[style*='background-image']").evaluate_all(
            """els => els.map((el, index) => ({
                index,
                tag: el.tagName,
                id: el.id || "",
                className: typeof el.className === "string" ? el.className : "",
                style: el.getAttribute("style") || ""
            }))"""
        )
        print("INLINE BACKGROUNDS:", len(backgrounds))
        for item in backgrounds:
            print("BACKGROUND:", item)
    except Exception as e:
        print("Background inspection failed:", e)

    print("===================================================\n")


def _extract_profile_photo_url(page):
    """Best-effort extraction of the logged-in student's profile photo."""
    try:
        candidates = page.locator("img").evaluate_all(
            """imgs => imgs.map(img => ({
                src: img.currentSrc || img.src || "",
                alt: img.alt || "",
                id: img.id || "",
                className: typeof img.className === "string" ? img.className : "",
                title: img.title || ""
            }))"""
        )

        keywords = ("profile", "avatar", "student", "user", "photo", "picture")
        for item in candidates:
            haystack = " ".join(
                str(item.get(key, "")).lower()
                for key in ("alt", "id", "className", "title")
            )
            src = str(item.get("src", "")).strip()
            if src and any(keyword in haystack for keyword in keywords):
                return urljoin(page.url, src)

    except Exception as e:
        print("Could not detect profile photo:", e)

    return None


def load_subject_details(details_token):
    """Load subject-wise attendance once and reuse it everywhere."""
    if not details_token:
        raise PortalUnavailableError(
            "Subject attendance data is not available for this session."
        )

    cached = _SUBJECT_DETAILS_CACHE.get(details_token)
    if cached:
        return cached

    portal_session = _get_portal_session(details_token)
    if not portal_session:
        raise PortalUnavailableError(
            "The saved portal session is no longer available. Please log in again."
        )

    with sync_playwright() as p:
        browser = None
        try:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                storage_state=portal_session["storage_state"]
            )
            page = context.new_page()
            subject_details = _fetch_subject_details(
                page,
                portal_session["course_data"],
            )
            _SUBJECT_DETAILS_CACHE[details_token] = subject_details
            print("Subject-wise attendance cached for token.")
            return subject_details
        except PortalUnavailableError:
            raise
        except Exception as e:
            print("Could not load subject-wise attendance:", e)
            raise PortalUnavailableError(
                "The portal did not return subject-wise attendance data."
            )
        finally:
            if browser is not None:
                try:
                    browser.close()
                except Exception as e:
                    print("Browser cleanup warning:", e)



def refresh_attendance(details_token):
    """Refresh aggregate attendance using the saved authenticated portal state."""
    if not details_token:
        raise PortalUnavailableError(
            "The saved portal session is no longer available. Please log in again."
        )

    portal_session = _get_portal_session(details_token)
    if not portal_session:
        raise PortalUnavailableError(
            "The saved portal session is no longer available. Please log in again."
        )

    attendance_data = []
    course_data = []

    with sync_playwright() as p:
        browser = None
        try:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                storage_state=portal_session["storage_state"]
            )
            page = context.new_page()

            def handle_response(response):
                try:
                    if "stu_getStudentBatchCourseAttendanceList.json" in response.url:
                        data = response.json()
                        if isinstance(data, list):
                            attendance_data.clear()
                            attendance_data.extend(data)
                            print("Refresh captured", len(attendance_data), "subjects")

                    elif "stu_getStudentBatchCourseList.json" in response.url:
                        data = response.json()
                        if isinstance(data, list):
                            course_data.clear()
                            course_data.extend(data)
                            print("Refresh captured", len(course_data), "course records")
                except Exception as e:
                    print("Could not read refresh response:", e)

            page.on("response", handle_response)

            page.goto(
                "https://nietcloud.niet.co.in/home.htm",
                wait_until="domcontentloaded",
                timeout=15000,
            )

            academic = page.locator('a[pid="20009"]')
            academic.wait_for(state="visible", timeout=10000)
            academic.click()

            courses = page.locator('a[pid="24732"]')
            courses.wait_for(state="visible", timeout=10000)
            courses.click()

            attendance_button = page.locator(
                'button[data-tab="attendanceTab"]'
            )
            attendance_button.wait_for(state="visible", timeout=10000)
            attendance_button.click()

            deadline = time.perf_counter() + 10
            while (
                (not attendance_data or not course_data)
                and time.perf_counter() < deadline
            ):
                page.wait_for_timeout(50)

            if not attendance_data:
                raise PortalUnavailableError(
                    "The saved NIET session could not retrieve fresh attendance."
                )

            if not course_data:
                raise PortalUnavailableError(
                    "The saved NIET session could not retrieve fresh course data."
                )

            portal_session["storage_state"] = page.context.storage_state()
            portal_session["course_data"] = list(course_data)
            profile_photo_url = _extract_profile_photo_url(page)
            if profile_photo_url:
                portal_session["profile_photo_url"] = profile_photo_url

            # Fresh aggregate data invalidates any previously cached
            # subject-wise snapshot for this same login session.
            _SUBJECT_DETAILS_CACHE.pop(details_token, None)

            attendance_data[0][
                "_bunkmaster_subject_details_token"
            ] = details_token

            print("Attendance refreshed using saved portal session.")
            return attendance_data

        except PortalUnavailableError:
            raise
        except Exception as e:
            print("Could not refresh attendance:", e)
            raise PortalUnavailableError(
                "The saved NIET session could not refresh attendance."
            )
        finally:
            if browser is not None:
                try:
                    browser.close()
                except Exception as e:
                    print("Browser cleanup warning:", e)

def get_today_attendance(details_token):
    """Use the shared subject cache to calculate today's planning state."""
    subject_details = load_subject_details(details_token)
    today = date.today()
    today_logged = 0

    for detail in subject_details:
        for record in detail.get("records", []):
            if not isinstance(record, dict):
                continue

            if _parse_portal_date(record.get("Date")) != today:
                continue

            try:
                count = int(record.get("noOfConsicativeLectur") or 1)
            except (TypeError, ValueError):
                count = 1

            today_logged += max(1, count)

    if is_teaching_day(today.isoformat()):
        remaining_today = max(0, 8 - today_logged)
    else:
        remaining_today = 0
        print("Today is not a teaching day; remaining classes: 0")

    return today_logged, remaining_today


def _parse_portal_date(value):
    """Convert the portal's attendance date string into a date."""
    if not value:
        return None

    value = str(value).strip()

    for fmt in ("%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass

    return None


def _fetch_subject_details(page, course_data):
    """Fetch and normalize each subject's raw attendance response once."""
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
        "subjects..."
    )

    for index, encrypted_id in enumerate(subject_ids, start=1):
        try:
            response = page.request.get(
                "https://nietcloud.niet.co.in/"
                "stu_getSubjectWiseStudentAttendance.json",
                params={"encoSubjectwiseStudentId": encrypted_id},
                timeout=15000,
            )

            if not response.ok:
                raise RuntimeError(
                    f"HTTP {response.status} while retrieving subject attendance"
                )

            records = response.json()

            if not isinstance(records, list):
                raise ValueError("Subject attendance response was not a list")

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
                f"{index}: {e}"
            )
            raise PortalUnavailableError(
                "The portal did not return subject attendance data for all subjects."
            )

    return subject_details

def get_attendance(username, password):
    total_start = time.perf_counter()
    attendance_data = []
    course_data = []

    with sync_playwright() as p:
        browser = None
        page = None

        try:
            try:
                browser = p.chromium.launch(headless=True)
            except Exception as e:
                print("Could not launch Chromium:", e)
                raise PortalUnavailableError("Unable to start the browser.")

            try:
                page = browser.new_page()
            except Exception as e:
                print("Could not create browser page:", e)
                raise PortalUnavailableError("Unable to create a browser session.")

            # Open login page.
            try:
                page.goto(
                    "https://nietcloud.niet.co.in/login.htm",
                    wait_until="domcontentloaded",
                    timeout=15000,
                )
            except Exception as e:
                print("Could not reach the college portal:", e)
                raise PortalUnavailableError(
                    "The NIET college portal is currently unreachable."
                )

            # Login.
            try:
                page.locator("#j_username").fill(username)
                page.locator("#password-1").fill(password)
                page.locator("button[type='submit']").click()
            except Exception as e:
                print("Could not submit login:", e)
                raise PortalUnavailableError("The NIET login page could not be used.")

            try:
                page.wait_for_url("**/home.htm", timeout=15000)
            except Exception:
                print("NIET login failed. Current URL:", page.url)
                if "nietcloud.niet.co.in" not in page.url:
                    raise PortalUnavailableError(
                        "The NIET portal became unreachable."
                    )
                raise PortalLoginError(
                    "The NIET portal was reached, but login was not successful."
                )

            # The profile source is not known yet. Print portal assets once
            # after login so the exact source can be identified safely.
            _inspect_profile_assets(page)

            # Capture both existing aggregate attendance and the course list.
            def handle_response(response):
                try:
                    if "stu_getStudentBatchCourseAttendanceList.json" in response.url:
                        data = response.json()
                        if isinstance(data, list):
                            attendance_data.clear()
                            attendance_data.extend(data)
                            print("Captured", len(attendance_data), "subjects")

                    elif "stu_getStudentBatchCourseList.json" in response.url:
                        data = response.json()
                        if isinstance(data, list):
                            course_data.clear()
                            course_data.extend(data)
                            print("Captured", len(course_data), "course records")
                except Exception as e:
                    print("Could not read portal response:", e)

            page.on("response", handle_response)

            # Open Academic Functions.
            try:
                academic = page.locator('a[pid="20009"]')
                academic.wait_for(state="visible", timeout=10000)
                academic.click()
            except Exception as e:
                print("Academic Functions could not be opened:", e)
                raise PortalUnavailableError(
                    "The NIET portal did not respond correctly after login."
                )

            # Open Courses. This also triggers the course-list request.
            try:
                courses = page.locator('a[pid="24732"]')
                courses.wait_for(state="visible", timeout=10000)
                courses.click()
            except Exception as e:
                print("Courses could not be opened:", e)
                raise PortalUnavailableError(
                    "The NIET portal did not respond correctly while opening courses."
                )

            # Open Attendance. This triggers the aggregate attendance request.
            try:
                attendance_button = page.locator(
                    'button[data-tab="attendanceTab"]'
                )
                attendance_button.wait_for(state="visible", timeout=10000)
                attendance_button.click()
            except Exception as e:
                print("Attendance section could not be opened:", e)
                raise PortalUnavailableError(
                    "The NIET attendance page could not be opened."
                )

            # Wait for both existing API responses.
            deadline = time.perf_counter() + 10
            while (
                (not attendance_data or not course_data)
                and time.perf_counter() < deadline
            ):
                page.wait_for_timeout(50)

            if not attendance_data:
                raise PortalUnavailableError(
                    "The attendance data could not be retrieved from the NIET portal."
                )

            if not course_data:
                raise PortalUnavailableError(
                    "The course data could not be retrieved from the NIET portal."
                )

            # Do not scan every subject on the initial dashboard load.
            # Keep the authenticated portal state server-side so expensive
            # subject-wise requests can be loaded only when a feature needs
            # them (for example, the attendance planner).
            details_token = uuid.uuid4().hex
            _PORTAL_SESSION_CACHE[details_token] = {
                "storage_state": page.context.storage_state(),
                "course_data": list(course_data),
                "profile_photo_url": _extract_profile_photo_url(page),
            }

            if _PORTAL_SESSION_CACHE[details_token]["profile_photo_url"]:
                print(
                    "Profile photo detected:",
                    _PORTAL_SESSION_CACHE[details_token]["profile_photo_url"]
                )
            else:
                print("No profile photo detected on NIET home page.")

            attendance_data[0][
                "_bunkmaster_subject_details_token"
            ] = details_token

            print("Portal session prepared for deferred subject-wise loading.")
            print(
                f"[TIME] TOTAL: {time.perf_counter() - total_start:.2f}s"
            )

            return attendance_data

        except (PortalUnavailableError, PortalLoginError):
            raise
        except Exception as e:
            print("Unexpected portal error:", e)
            raise PortalUnavailableError(
                "The NIET portal is currently unavailable."
            )
        finally:
            if browser is not None:
                try:
                    browser.close()
                except Exception as e:
                    print("Browser cleanup warning:", e)
                except Exception:
                    pass
