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
_PROFILE_PHOTO_CACHE = {}
_TODAY_ATTENDANCE_CACHE = {}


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
    _PROFILE_PHOTO_CACHE.pop(details_token, None)
    _TODAY_ATTENDANCE_CACHE.pop(details_token, None)


def get_portal_profile(details_token):
    """Return lightweight profile data kept with the authenticated portal session."""
    portal_session = _get_portal_session(details_token)
    if not portal_session:
        return {}
    return {
        "photo_url": portal_session.get("profile_photo_url")
    }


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

    with sync_playwright() as p:
        browser = None
        try:
            browser = p.chromium.launch(headless=True)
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
            print("Could not fetch NIET profile photo:", e)
            raise PortalUnavailableError(
                "The NIET profile photo could not be loaded."
            )
        finally:
            if browser is not None:
                try:
                    browser.close()
                except Exception as e:
                    print("Browser cleanup warning:", e)


def _extract_profile_photo_url(page):
    """Return the authenticated student's profile photo endpoint."""
    try:
        photo = page.locator("#studentProfilePhoto")
        src = photo.get_attribute("src")
        if src:
            return urljoin(page.url, src)
    except Exception as e:
        print("Could not read student profile photo:", e)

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



def get_today_attendance_details(details_token):
    """Return today's class records and the shared planning counts."""
    if details_token in _TODAY_ATTENDANCE_CACHE:
        return _TODAY_ATTENDANCE_CACHE[details_token]

    subject_details = load_subject_details(details_token)
    today = date.today()
    today_classes = []
    today_logged = 0
    present = 0
    absent = 0

    for detail in subject_details:
        subject_name = detail.get("subject_name", "Unknown")
        for record in detail.get("records", []):
            if not isinstance(record, dict):
                continue
            if _parse_portal_date(record.get("Date")) != today:
                continue

            try:
                count = int(record.get("noOfConsicativeLectur") or 1)
            except (TypeError, ValueError):
                count = 1
            count = max(1, count)
            today_logged += count

            raw_status = str(record.get("presenty") or "").strip()
            normalized_status = raw_status.lower()
            if normalized_status in {"p", "present"} or "present" in normalized_status:
                status = "present"
                present += count
            elif normalized_status in {"a", "absent"} or "absent" in normalized_status:
                status = "absent"
                absent += count
            else:
                status = "unknown"

            today_classes.append({
                "subject": subject_name,
                "time": " - ".join(
                    value for value in (
                        str(record.get("stime") or "").strip(),
                        str(record.get("etime") or "").strip(),
                    )
                    if value
                ),
                "session": str(record.get("sessionNo") or "").strip(),
                "status": status,
                "status_label": raw_status or "Not marked",
                "classes": count,
            })

    today_classes.sort(key=lambda item: (item["time"], item["subject"]))

    if is_teaching_day(today.isoformat()):
        remaining_today = max(0, 8 - today_logged)
    else:
        remaining_today = 0
        print("Today is not a teaching day; remaining classes: 0")

    result = {
        "date": today.isoformat(),
        "present": present,
        "absent": absent,
        "logged": today_logged,
        "remaining": remaining_today,
        "classes": today_classes,
    }
    _TODAY_ATTENDANCE_CACHE[details_token] = result
    return result


def get_today_attendance(details_token):
    """Return today's counts for the existing planner flow."""
    details = get_today_attendance_details(details_token)
    return details["logged"], details["remaining"]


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
            except Exception as e:
                print("NIET login wait/check failed:", e)
                print("NIET login diagnostic URL:", page.url)
                try:
                    print("NIET login diagnostic title:", page.title())
                except Exception as diagnostic_error:
                    print("NIET login diagnostic title unavailable:", diagnostic_error)

                try:
                    visible_controls = page.locator("a, button").evaluate_all(
                        """elements => elements
                            .filter(element => {
                                const style = window.getComputedStyle(element);
                                const rect = element.getBoundingClientRect();
                                return style.display !== 'none' &&
                                    style.visibility !== 'hidden' &&
                                    rect.width > 0 && rect.height > 0;
                            })
                            .slice(0, 40)
                            .map(element => ({
                                tag: element.tagName.toLowerCase(),
                                text: (element.innerText || '').trim(),
                                id: element.id || '',
                                pid: element.getAttribute('pid') || '',
                                href: element.getAttribute('href') || ''
                            }))"""
                    )
                    print("NIET login visible controls:", visible_controls)
                except Exception as diagnostic_error:
                    print("NIET login controls unavailable:", diagnostic_error)

                try:
                    username_visible = page.locator("#j_username").is_visible()
                    password_visible = page.locator("#password-1").is_visible()
                    print(
                        "NIET login fields remain:",
                        {"username": username_visible, "password": password_visible}
                    )
                except Exception as diagnostic_error:
                    print("NIET login field check unavailable:", diagnostic_error)

                try:
                    body_text = page.locator("body").inner_text(timeout=3000)
                    body_text = " ".join(body_text.split())
                    print("NIET login body snippet:", body_text[:1500])
                except Exception as diagnostic_error:
                    print("NIET login body snippet unavailable:", diagnostic_error)

                if "nietcloud.niet.co.in" not in page.url:
                    raise PortalUnavailableError(
                        "The NIET portal became unreachable."
                    )
                raise PortalLoginError(
                    "The NIET portal was reached, but login was not successful."
                )

            # The profile image is already present in the logged-in portal DOM
            # when the home page renders. Read it without waiting on it so a
            # missing/slow image can never delay attendance retrieval.
            profile_photo_url = _extract_profile_photo_url(page)
            if profile_photo_url:
                print("Profile photo detected:", profile_photo_url)
            else:
                print("No profile photo detected on NIET home page.")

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
                print("NIET post-login URL:", page.url)
                try:
                    print("NIET post-login title:", page.title())
                except Exception as diagnostic_error:
                    print("NIET post-login title unavailable:", diagnostic_error)

                try:
                    visible_links = page.locator("a").evaluate_all(
                        """elements => elements
                            .filter(element => {
                                const style = window.getComputedStyle(element);
                                const rect = element.getBoundingClientRect();
                                return style.display !== 'none' &&
                                    style.visibility !== 'hidden' &&
                                    rect.width > 0 && rect.height > 0;
                            })
                            .slice(0, 80)
                            .map(element => ({
                                text: (element.innerText || '').trim(),
                                id: element.id || '',
                                pid: element.getAttribute('pid') || '',
                                href: element.getAttribute('href') || '',
                                classes: element.className || ''
                            }))"""
                    )
                    print("NIET post-login visible links:", visible_links)
                except Exception as diagnostic_error:
                    print("NIET post-login links unavailable:", diagnostic_error)

                try:
                    visible_buttons = page.locator("button").evaluate_all(
                        """elements => elements
                            .filter(element => {
                                const style = window.getComputedStyle(element);
                                const rect = element.getBoundingClientRect();
                                return style.display !== 'none' &&
                                    style.visibility !== 'hidden' &&
                                    rect.width > 0 && rect.height > 0;
                            })
                            .slice(0, 40)
                            .map(element => ({
                                text: (element.innerText || '').trim(),
                                id: element.id || '',
                                type: element.getAttribute('type') || '',
                                classes: element.className || ''
                            }))"""
                    )
                    print("NIET post-login visible buttons:", visible_buttons)
                except Exception as diagnostic_error:
                    print("NIET post-login buttons unavailable:", diagnostic_error)

                try:
                    body_text = page.locator("body").inner_text(timeout=3000)
                    body_text = " ".join(body_text.split())
                    print("NIET post-login body snippet:", body_text[:2500])
                except Exception as diagnostic_error:
                    print("NIET post-login body snippet unavailable:", diagnostic_error)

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

            # Open Attendance. NIET has served the attendance control in
            # more than one shape over time. Prefer the known tab selector,
            # then fall back to a visible Attendance link/button on the
            # current courses page instead of assuming one fixed DOM.
            try:
                attendance_button = page.locator(
                    'button[data-tab="attendanceTab"]'
                ).first

                try:
                    attendance_button.wait_for(state="visible", timeout=5000)
                except Exception:
                    attendance_button = page.locator(
                        'a, button'
                    ).filter(has_text=__import__("re").compile(r"attendance", __import__("re").IGNORECASE)).first
                    attendance_button.wait_for(state="visible", timeout=10000)

                print(
                    "Opening NIET attendance control:",
                    attendance_button.inner_text().strip()
                )
                attendance_button.click()
            except Exception as e:
                print("Attendance section could not be opened:", e)
                try:
                    print(
                        "Attendance-like controls on current page:",
                        page.locator('a, button').all_inner_texts()
                    )
                except Exception:
                    pass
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
                "profile_photo_url": profile_photo_url,
                # Keep the authenticated photo endpoint; the browser session
                # remains available server-side for serving it later.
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
