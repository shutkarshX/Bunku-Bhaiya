from datetime import date, datetime
from playwright.sync_api import sync_playwright

from academic_calendar import is_teaching_day
from .cache import (
    _get_portal_session,
    _SUBJECT_DETAILS_CACHE,
    _SINGLE_SUBJECT_CACHE,
    _TODAY_ATTENDANCE_CACHE,
    _SCHEDULE_CACHE,
)
from .client import (
    NIET_BASE_URL,
    _extract_cookies_dict,
    _http_get_json,
    _fetch_single_subject_http,
    _fetch_subject_details_http,
)
from .browser import _fetch_subject_details
from .exceptions import PortalLoginError, PortalUnavailableError


def _normalize_subject_id(value):
    """Normalize portal subject IDs for reliable cross-API matching."""
    return "" if value is None else str(value).strip()


def _get_attendance_subject_name(subject):
    """Return the human-readable name from an attendance subject record."""
    return (
        subject.get("subjectName")
        or subject.get("courseName")
        or subject.get("subject_name")
        or subject.get("subName")
        or subject.get("name")
    )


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


def get_single_subject_detail(details_token, index):
    """Fetch attendance records for a single subject on demand (lazy loading)."""
    if not details_token:
        raise PortalUnavailableError("Subject attendance data is not available for this session.")

    cache_key = (details_token, index)
    if cache_key in _SINGLE_SUBJECT_CACHE:
        return _SINGLE_SUBJECT_CACHE[cache_key]

    # If all subjects were already fetched (e.g. via date search), reuse from full cache
    all_cached = _SUBJECT_DETAILS_CACHE.get(details_token)
    if all_cached and 0 <= index < len(all_cached):
        return all_cached[index]

    portal_session = _get_portal_session(details_token)
    if not portal_session:
        raise PortalLoginError("The saved portal session is no longer available. Please log in again.")

    course_data = portal_session.get("course_data") or []
    if not course_data:
        raise PortalUnavailableError("Course data is not available.")

    attendance_subjects = portal_session.get("attendance_subjects") or []
    target_course = None

    # First attempt: match with attendance_subjects[index] by subject code or subject name
    if 0 <= index < len(attendance_subjects):
        subj = attendance_subjects[index]
        s_code = str(subj.get("subjectCode") or subj.get("courseCode") or "").strip().lower()
        s_name = str(_get_attendance_subject_name(subj) or "").strip().lower()
        for c in course_data:
            c_code = str(c.get("subjectCode") or c.get("courseCode") or "").strip().lower()
            c_name = str(c.get("subjectName") or c.get("courseName") or "").strip().lower()
            if (s_code and c_code and s_code == c_code) or (s_name and c_name and s_name == c_name):
                target_course = c
                break

    # Second attempt: fallback to direct index if within bounds
    if not target_course and 0 <= index < len(course_data):
        target_course = course_data[index]

    if not target_course:
        raise PortalUnavailableError(f"Subject index {index} is out of range.")

    encrypted_id = target_course.get("encoSubjectwiseStudentId")
    if not encrypted_id:
        raise PortalUnavailableError("Subject attendance ID not found in course data.")

    cookies = portal_session.get("cookies")
    if not cookies and portal_session.get("storage_state"):
        cookies = _extract_cookies_dict(portal_session["storage_state"])

    detail = _fetch_single_subject_http(encrypted_id, index + 1, course_data, cookies)
    if detail:
        _SINGLE_SUBJECT_CACHE[cache_key] = detail
        return detail

    raise PortalUnavailableError("Could not retrieve details for this subject.")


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
        raise PortalLoginError(
            "The saved portal session is no longer available. Please log in again."
        )

    cookies = portal_session.get("cookies")
    if not cookies and portal_session.get("storage_state"):
        cookies = _extract_cookies_dict(portal_session["storage_state"])

    # Fast path: Fetch all subjects in parallel via direct HTTP (takes ~200-300ms, no browser launch)
    if cookies:
        try:
            subject_details = _fetch_subject_details_http(cookies, portal_session["course_data"])
            if subject_details:
                _SUBJECT_DETAILS_CACHE[details_token] = subject_details
                print(f"[FAST API] Subject-wise attendance cached via parallel HTTP ({len(subject_details)} subjects).", flush=True)
                return subject_details
        except Exception as e:
            print("Direct HTTP parallel subject loading warning (falling back to browser):", e, flush=True)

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
            print("Subject-wise attendance cached for token.", flush=True)
            return subject_details
        except PortalUnavailableError:
            raise
        except Exception as e:
            print("Could not load subject-wise attendance:", e, flush=True)
            raise PortalUnavailableError(
                "The portal did not return subject-wise attendance data."
            )
        finally:
            if browser is not None:
                try:
                    browser.close()
                except Exception as e:
                    print("Browser cleanup warning:", e, flush=True)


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
        raise PortalLoginError("The saved portal session is no longer available. Please log in again.")

    cookies = portal_session.get("cookies")
    if not cookies and portal_session.get("storage_state"):
        cookies = _extract_cookies_dict(portal_session["storage_state"])

    timetable_payload = None

    # Fast path: Fetch timetable via direct HTTP (takes ~40ms, zero browser overhead)
    if cookies:
        try:
            timetable_payload = _http_get_json(
                f"{NIET_BASE_URL}/stu_getTodaysScheduleForStudentLoggedIn.json",
                params={"date": target_date.strftime("%b %d,%Y")},
                cookies=cookies,
                timeout=12,
            )
            if timetable_payload is not None:
                print(f"[FAST API] Timetable retrieved via direct HTTP in ~40ms.", flush=True)
        except Exception as e:
            print("Direct HTTP timetable warning (falling back to browser):", e, flush=True)

    # Fallback to Playwright if direct HTTP failed or returned None
    if timetable_payload is None and portal_session.get("storage_state"):
        with sync_playwright() as p:
            browser = None
            try:
                browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
                context = browser.new_context(storage_state=portal_session["storage_state"])
                response = context.request.get(
                    "https://nietcloud.niet.co.in/stu_getTodaysScheduleForStudentLoggedIn.json",
                    params={"date": target_date.strftime("%b %d,%Y")}, timeout=15000,
                )
                if response.ok:
                    timetable_payload = response.json()
            except Exception as e:
                print(f"Browser timetable retrieval warning: {e}", flush=True)
            finally:
                if browser is not None:
                    try:
                        browser.close()
                    except Exception:
                        pass

    if timetable_payload is None:
        raise PortalUnavailableError("The portal did not return the timetable for the selected date.")

    timetable = []
    if isinstance(timetable_payload, list):
        for group in timetable_payload:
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
        subject_name = subject_names.get(item.get("subjectId")) or item.get("sub") or item.get("subShortName") or "Unknown subject"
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


def get_today_attendance_details(details_token, target_date=None):
    """Return attendance and timetable data for a selected date."""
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
    except (PortalUnavailableError, PortalLoginError) as error:
        print(f"Timetable unavailable for {target_date.isoformat()}; using attendance records only: {error}", flush=True)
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

    calendar_dates = sorted([
        date.fromisoformat(value)
        for value in TEACHING_DAYS
        if date.fromisoformat(value) < today
    ], reverse=True)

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
        target_date = max(recorded_dates)
    elif calendar_dates:
        target_date = calendar_dates[0]
    else:
        raise PortalUnavailableError("No previous teaching day is available.")

    return get_today_attendance_details(details_token, target_date)


def get_today_attendance(details_token):
    """Return today's counts for the existing planner flow."""
    details = get_today_attendance_details(details_token)
    return details["logged"], details["remaining"]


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
