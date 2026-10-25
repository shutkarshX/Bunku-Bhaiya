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
_SCHEDULE_CACHE = {}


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
    _SCHEDULE_CACHE.pop(details_token, None)
    # Date-specific journey cache entries use (token, ISO date) keys.
    for cache in (_TODAY_ATTENDANCE_CACHE, _SCHEDULE_CACHE):
        for key in list(cache):
            if isinstance(key, tuple) and key and key[0] == details_token:
                cache.pop(key, None)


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
    """Return the authenticated student's profile photo endpoint without blocking login."""
    try:
        photo = page.locator("#studentProfilePhoto")
        # count() does not wait for a missing element; get_attribute() alone
        # can wait for Playwright's full default timeout when it is absent.
        if photo.count() == 0:
            print("No #studentProfilePhoto element on NIET home page.")
            return None

        src = photo.get_attribute("src", timeout=1500)
        if src:
            return urljoin(page.url, src)
    except Exception as e:
        print("Could not read student profile photo (non-fatal):", e)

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
            browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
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



def get_today_attendance_details(details_token, target_date=None):
    """Return attendance and timetable data for a selected date.

    With no target_date this is today's data, preserving the existing planner API.
    Passing a historical date is for display only and does not update planner state.
    """
    target_date = target_date or date.today()
    cache_key = (details_token, target_date.isoformat())
    if cache_key in _TODAY_ATTENDANCE_CACHE:
        return _TODAY_ATTENDANCE_CACHE[cache_key]

    subject_details = load_subject_details(details_token)
    portal_session = _get_portal_session(details_token) or {}
    attendance_subject_ids = {}
    for subject in portal_session.get("attendance_subjects") or []:
        if not isinstance(subject, dict):
            continue
        subject_name = _get_attendance_subject_name(subject)
        subject_id = subject.get("subjectId") or subject.get("subjectID") or subject.get("subject_id")
        if subject_name and subject_id:
            attendance_subject_ids[str(subject_name).strip()] = _normalize_subject_id(subject_id)

    day_classes = []
    day_logged = 0
    present = 0
    absent = 0

    for detail in subject_details:
        subject_name = detail.get("subject_name", "Unknown")
        for record in detail.get("records", []):
            if not isinstance(record, dict):
                continue
            if _parse_portal_date(record.get("Date")) != target_date:
                continue

            try:
                count = int(record.get("noOfConsicativeLectur") or 1)
            except (TypeError, ValueError):
                count = 1
            count = max(1, count)
            day_logged += count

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

            day_classes.append({
                "subject_id": attendance_subject_ids.get(str(subject_name).strip(), ""),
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

    day_classes.sort(key=lambda item: (item["time"], item["subject"]))
    is_today = target_date == date.today()
    if is_today and is_teaching_day(target_date.isoformat()):
        remaining = max(0, 8 - day_logged)
    else:
        remaining = 0

    try:
        schedule = load_today_schedule(details_token, target_date)
    except PortalUnavailableError as error:
        # Attendance history can still be useful even when the timetable API
        # is empty or temporarily unavailable.
        print(f"Timetable unavailable for {target_date.isoformat()}; using attendance records only:", error)
        schedule = []

    formatted_date = target_date.strftime("%A, %d %B %Y")
    result = {
        "date": target_date.isoformat(),
        "is_today": is_today,
        "date_label": f"Today · {target_date.strftime('%d %B %Y')}" if is_today else formatted_date,
        "date_display": formatted_date,
        "present": present,
        "absent": absent,
        "logged": day_logged,
        "remaining": remaining,
        "classes": day_classes,
        "schedule": schedule,
    }
    _TODAY_ATTENDANCE_CACHE[cache_key] = result
    return result


def get_previous_teaching_day(details_token):
    """Return the latest teaching-day journey before today with recorded attendance."""
    today = date.today()
    from academic_calendar import TEACHING_DAYS

    # Check the latest teaching dates before today
    calendar_dates = sorted([
        date.fromisoformat(value)
        for value in TEACHING_DAYS
        if date.fromisoformat(value) < today
    ], reverse=True)

    # First, let's look across subject records to find the most recent date classes were actually held
    recorded_dates = set()
    try:
        subject_details = load_subject_details(details_token)
        for detail in subject_details:
            for rec in detail.get("records") or []:
                if isinstance(rec, dict):
                    d = _parse_portal_date(rec.get("Date"))
                    if d and d < today:
                        recorded_dates.add(d)
    except Exception:
        pass

    target_date = None
    if recorded_dates:
        # Latest date that actually has attendance marks logged in the portal
        target_date = max(recorded_dates)
    elif calendar_dates:
        target_date = calendar_dates[0]
    else:
        raise PortalUnavailableError("No previous teaching day is available.")

    return get_today_attendance_details(details_token, target_date)



def _normalize_subject_id(value):
    """Normalize portal subject IDs for reliable cross-API matching."""
    return "" if value is None else str(value).strip()


def _get_attendance_subject_name(subject):
    """Return the human-readable name from an attendance subject record."""
    return (subject.get("subjectName") or subject.get("courseName")
            or subject.get("subject_name") or subject.get("subName")
            or subject.get("name"))


def load_today_schedule(details_token, target_date=None):
    """Load NIET's timetable for a selected date and resolve subject IDs."""
    if not details_token:
        raise PortalUnavailableError("The schedule is not available for this session.")
    target_date = target_date or date.today()
    cache_key = (details_token, target_date.isoformat())
    if cache_key in _SCHEDULE_CACHE:
        return _SCHEDULE_CACHE[cache_key]

    portal_session = _get_portal_session(details_token)
    if not portal_session:
        raise PortalUnavailableError("The saved portal session is no longer available. Please log in again.")

    with sync_playwright() as p:
        browser = None
        try:
            browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
            context = browser.new_context(storage_state=portal_session["storage_state"])
            response = context.request.get(
                "https://nietcloud.niet.co.in/stu_getTodaysScheduleForStudentLoggedIn.json",
                params={"date": target_date.strftime("%b %d,%Y")}, timeout=15000,
            )
            if not response.ok:
                raise RuntimeError(f"HTTP {response.status} while retrieving timetable for {target_date.isoformat()}")
            payload = response.json()
            timetable = []
            if isinstance(payload, list):
                for group in payload:
                    if isinstance(group, dict) and isinstance(group.get("timetable"), list):
                        timetable.extend(x for x in group["timetable"] if isinstance(x, dict))

            subject_names = {}
            for subject in portal_session.get("attendance_subjects") or []:
                if not isinstance(subject, dict):
                    continue
                subject_id = subject.get("subjectId") or subject.get("subjectID") or subject.get("subject_id")
                subject_name = _get_attendance_subject_name(subject)
                if subject_id and subject_name:
                    subject_names[_normalize_subject_id(subject_id)] = subject_name

            schedule = []
            for item in timetable:
                subject_id = _normalize_subject_id(item.get("subjectId"))
                subject_name = subject_names.get(subject_id) or item.get("sub") or item.get("subShortName") or "Unknown subject"
                schedule.append({
                    "subject_id": subject_id,
                    "subject": subject_name,
                    "code": item.get("subShortName") or item.get("sub") or "",
                    "start_time": item.get("startTimeHHMMA") or item.get("startTimeHM") or "",
                    "end_time": item.get("endTimeHHMMA") or item.get("endTimeHM") or "",
                    "type": item.get("lecDesc") or "",
                })

            def schedule_sort_key(item):
                value = str(item.get("start_time") or "")
                for fmt in ("%I:%M %p", "%H:%M:%S"):
                    try:
                        return datetime.strptime(value, fmt)
                    except ValueError:
                        pass
                return datetime.max

            schedule.sort(key=schedule_sort_key)
            _SCHEDULE_CACHE[cache_key] = schedule
            return schedule
        except PortalUnavailableError:
            raise
        except Exception as e:
            print(f"Could not load NIET schedule for {target_date.isoformat()}:", e)
            raise PortalUnavailableError("The portal did not return the timetable for the selected date.")
        finally:
            if browser is not None:
                try:
                    browser.close()
                except Exception as e:
                    print("Browser cleanup warning:", e)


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


def get_attendance_for_date(details_token, target_date):
    """Summarize all subjects' recorded attendance for one selected date."""
    if isinstance(target_date, str):
        try:
            target_date = date.fromisoformat(target_date)
        except ValueError as error:
            raise ValueError("Date must use YYYY-MM-DD format.") from error
    if target_date > date.today():
        raise ValueError("Choose today or an earlier date.")

    subject_details = load_subject_details(details_token)
    portal_session = _get_portal_session(details_token) or {}
    detail_by_name = {
        str(detail.get("subject_name") or "").strip().casefold(): detail
        for detail in subject_details
    }
    subjects = []
    summary = {"present": 0, "absent": 0, "unmarked": 0, "no_record_subjects": 0, "classes": 0}

    def summarize_records(records):
        present = absent = unmarked = classes = 0
        for record in records:
            try:
                count = max(1, int(record.get("noOfConsicativeLectur") or 1))
            except (TypeError, ValueError):
                count = 1
            classes += count
            raw_status = str(record.get("presenty") or "").strip().lower()
            if raw_status in {"p", "present"} or "present" in raw_status:
                present += count
            elif raw_status in {"a", "absent"} or "absent" in raw_status:
                absent += count
            else:
                unmarked += count
        if not records:
            status = "no_record"
        elif sum(bool(value) for value in (present, absent, unmarked)) > 1:
            status = "mixed"
        elif present:
            status = "present"
        elif absent:
            status = "absent"
        else:
            status = "unmarked"
        return present, absent, unmarked, classes, status

    for subject in portal_session.get("attendance_subjects") or []:
        if not isinstance(subject, dict):
            continue
        name = _get_attendance_subject_name(subject) or "Unknown subject"
        detail = detail_by_name.get(str(name).strip().casefold())
        matching_records = [
            record for record in (detail.get("records") or [])
            if isinstance(record, dict) and _parse_portal_date(record.get("Date")) == target_date
        ] if detail else []
        present, absent, unmarked, classes, status = summarize_records(matching_records)
        if not matching_records:
            summary["no_record_subjects"] += 1
        summary["present"] += present
        summary["absent"] += absent
        summary["unmarked"] += unmarked
        summary["classes"] += classes
        subjects.append({
            "subject": name,
            "code": subject.get("subjectCode") or subject.get("courseCode") or "-",
            "faculty": subject.get("facultyName") or "-",
            "status": status,
            "present": present,
            "absent": absent,
            "unmarked": unmarked,
            "classes": classes,
        })

    # Preserve dated records if the portal's subject labels differ between APIs.
    known_names = {item["subject"].strip().casefold() for item in subjects}
    for detail in subject_details:
        name = str(detail.get("subject_name") or "Unknown subject").strip()
        if name.casefold() in known_names:
            continue
        matching_records = [
            record for record in (detail.get("records") or [])
            if isinstance(record, dict) and _parse_portal_date(record.get("Date")) == target_date
        ]
        if not matching_records:
            continue
        present, absent, unmarked, classes, status = summarize_records(matching_records)
        subjects.append({"subject": name, "code": "-", "faculty": "-", "status": status,
                         "present": present, "absent": absent, "unmarked": unmarked, "classes": classes})
        summary["present"] += present
        summary["absent"] += absent
        summary["unmarked"] += unmarked
        summary["classes"] += classes

    return {
        "date": target_date.isoformat(),
        "date_label": "Today" if target_date == date.today() else target_date.strftime("%A, %d %B %Y"),
        "summary": summary,
        "subjects": subjects,
    }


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
                browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
            except Exception as e:
                print("Could not launch Chromium:", e)
                raise PortalUnavailableError("Unable to start the browser.")

            try:
                page = browser.new_page(viewport={"width": 1280, "height": 800})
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

                # Capture only genuine non-aborted browser failures
                page.on(
                    "requestfailed",
                    lambda request: print(
                        "[NIET request failed]", request.method,
                        request.url.split("?", 1)[0],
                        request.failure,
                    ) if request.failure != "net::ERR_ABORTED" and request.failure != "net::ERR_FAILED"
                    and request.resource_type in ("document", "script", "xhr", "fetch") else None,
                )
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

            # Login. If the expected selectors are missing, capture what NIET
            # actually returned before classifying the failure.
            try:
                username_input = page.locator("#j_username")
                password_input = page.locator("#password-1")

                username_input.wait_for(state="visible", timeout=10000)
                password_input.wait_for(state="visible", timeout=5000)

                username_input.fill(username)
                password_input.fill(password)
                page.locator("button[type='submit']").click()
            except Exception as e:
                print("Could not use the expected NIET login form:", e)
                print("NIET diagnostic URL:", page.url)

                try:
                    print("NIET diagnostic title:", page.title())
                except Exception as title_error:
                    print("Could not read NIET page title:", title_error)

                try:
                    inputs = page.locator("input")
                    count = inputs.count()
                    print("NIET input count:", count)
                    for index in range(min(count, 20)):
                        field = inputs.nth(index)
                        print(
                            "NIET input",
                            index,
                            "type=", field.get_attribute("type"),
                            "name=", field.get_attribute("name"),
                            "id=", field.get_attribute("id"),
                            "placeholder=", field.get_attribute("placeholder"),
                        )
                except Exception as input_error:
                    print("Could not inspect NIET inputs:", input_error)

                try:
                    body_text = page.locator("body").inner_text(timeout=3000)
                    print("NIET visible text:")
                    print(body_text[:5000])
                except Exception as body_error:
                    print("Could not read NIET page text:", body_error)

                try:
                    page.screenshot(path="niet_login_diagnostic.png", full_page=True)
                    with open("niet_login_diagnostic.html", "w", encoding="utf-8") as diagnostic_file:
                        diagnostic_file.write(page.content())
                    print("NIET diagnostic files saved: niet_login_diagnostic.html and niet_login_diagnostic.png")
                except Exception as capture_error:
                    print("Could not save NIET diagnostic files:", capture_error)

                raise PortalUnavailableError(
                    "The NIET login page did not expose the expected login form."
                )

            # NIET can complete the navigation to home.htm without
            # Playwright's wait_for_url() resolving reliably. Treat the
            # final browser URL as the source of truth after a short grace
            # period instead of turning a navigation timeout into a login
            # failure.
            try:
                page.wait_for_url("**/home.htm", timeout=15000)
            except Exception:
                page.wait_for_timeout(1000)

            current_url = page.url.rstrip("/")

            if not current_url.endswith("/home.htm"):
                print("NIET login failed. Current URL:", page.url)
                if "nietcloud.niet.co.in" not in current_url:
                    raise PortalUnavailableError(
                        "The NIET portal became unreachable."
                    )
                raise PortalLoginError(
                    "The NIET portal was reached, but login was not successful."
                )

            print("NIET login successful. Current URL:", page.url)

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

            # Open Academic Functions. If the known selector has changed,
            # log the actual navigation controls before deciding what to fix.
            try:
                academic = page.locator('a[pid="20009"]')
                if academic.count() == 0:
                    raise RuntimeError('Expected selector a[pid="20009"] was not present')
                academic.wait_for(state="visible", timeout=5000)
                academic.click()
            except Exception as e:
                print("Academic Functions could not be opened:", e)
                print("NIET post-login URL:", page.url)
                try:
                    print("NIET post-login title:", page.title())
                except Exception as title_error:
                    print("Could not read NIET title:", title_error)

                # Report navigation controls only; avoid dumping the full
                # page text, which can contain personal attendance details.
                for frame_index, frame in enumerate(page.frames):
                    print(
                        f"NIET frame {frame_index}:",
                        "url=", frame.url,
                        "name=", frame.name,
                    )
                    try:
                        controls = frame.locator(
                            'a, button, [role="menuitem"], [role="tab"]'
                        )
                        count = controls.count()
                        print(f"NIET frame {frame_index} navigation control count:", count)
                        for control_index in range(min(count, 100)):
                            control = controls.nth(control_index)
                            try:
                                label = " ".join(control.inner_text(timeout=500).split())
                                pid = control.get_attribute("pid", timeout=500)
                                href = control.get_attribute("href", timeout=500)
                                role = control.get_attribute("role", timeout=500)
                                if label or pid or href or role:
                                    print(
                                        "  control",
                                        control_index,
                                        "label=", label[:120],
                                        "pid=", pid,
                                        "href=", href,
                                        "role=", role,
                                    )
                            except Exception:
                                continue
                    except Exception as frame_error:
                        print("Could not inspect navigation controls:", frame_error)

                try:
                    page.screenshot(path="niet_post_login_diagnostic.png", full_page=True)
                    with open("niet_post_login_diagnostic.html", "w", encoding="utf-8") as diagnostic_file:
                        diagnostic_file.write(page.content())
                    print(
                        "Saved local post-login diagnostics: "
                        "niet_post_login_diagnostic.html and niet_post_login_diagnostic.png"
                    )
                except Exception as capture_error:
                    print("Could not save post-login diagnostics:", capture_error)

                raise PortalUnavailableError(
                    "NIET login succeeded, but the Academic Functions navigation control "
                    "could not be found. Check the post-login diagnostic output."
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

            # Wait a brief moment for the tab strip to attach to DOM
            page.wait_for_timeout(500)

            # Open Attendance. NIET has served the attendance control in
            # more than one shape over time. We try multiple robust approaches:
            # 1. Direct JavaScript click on element matching 'Attendance'
            # 2. Known selectors
            # 3. page.request API fallback if UI click doesn't trigger
            try:
                clicked = False

                # Approach 1: Try JavaScript direct trigger (handles hidden/styled/scrolled tabs instantly)
                try:
                    clicked = page.evaluate("""() => {
                        // Look for elements with text Attendance or id/data-tab
                        const candidates = Array.from(document.querySelectorAll('*'));
                        for (const el of candidates) {
                            const txt = (el.textContent || '').trim().toLowerCase();
                            const dataTab = el.getAttribute('data-tab') || '';
                            const id = el.id || '';
                            if (dataTab === 'attendanceTab' || id === 'attendanceTab' || txt === 'attendance') {
                                if (['a', 'button', 'li', 'span', 'div'].includes(el.tagName.toLowerCase())) {
                                    el.scrollIntoView({ behavior: 'auto', block: 'center' });
                                    el.click();
                                    return true;
                                }
                            }
                        }
                        return false;
                    }""")
                    if clicked:
                        print("Successfully triggered Attendance click via JavaScript evaluation.")
                except Exception as js_err:
                    print("JS evaluation attempt:", js_err)

                # Approach 2: Selectors if JS click didn't execute
                if not clicked:
                    selectors = [
                        'button[data-tab="attendanceTab"]',
                        'a[data-tab="attendanceTab"]',
                        '[data-tab="attendanceTab"]',
                        'text="Attendance"',
                        'button:has-text("Attendance")',
                        'a:has-text("Attendance")',
                    ]
                    for sel in selectors:
                        loc = page.locator(sel).first
                        try:
                            if loc.count() > 0:
                                loc.click(force=True, timeout=2000)
                                clicked = True
                                print(f"Opened attendance section via locator: {sel}")
                                break
                        except Exception:
                            continue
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

            # If attendance_data wasn't received via tab click, fetch it directly via page.request!
            if not attendance_data:
                print("Attendance data not captured via click; fetching via authenticated page.request...")
                try:
                    resp = page.request.get(
                        "https://nietcloud.niet.co.in/stu_getStudentBatchCourseAttendanceList.json",
                        timeout=8000
                    )
                    if resp.ok:
                        data = resp.json()
                        if isinstance(data, list) and data:
                            attendance_data.clear()
                            attendance_data.extend(data)
                            print("Captured", len(attendance_data), "subjects via direct session request!")
                except Exception as direct_req_err:
                    print("Direct request attempt failed:", direct_req_err)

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
                "attendance_subjects": list(attendance_data),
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