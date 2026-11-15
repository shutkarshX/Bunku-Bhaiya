from datetime import date, datetime
from playwright.sync_api import sync_playwright

from academic_calendar import is_teaching_day
from .cache import (
    _get_portal_session,
    _SUBJECT_DETAILS_CACHE,
    _SINGLE_SUBJECT_CACHE,
    _SUBJECT_CACHE,
    _TODAY_ATTENDANCE_CACHE,
    _SCHEDULE_CACHE,
    get_cached_subject,
    set_cached_subject,
    get_all_cached_subjects,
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

    for fmt in ("%b %d, %Y", "%B %d, %Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass

    return None


def _find_course_in_portal_session(portal_session, subject_id=None, subject_name=None, subject_code=None, index=None):
    """Resolve a course dict from portal_session using index, subjectId, name, or code."""
    course_data = portal_session.get("course_data") or []
    attendance_subjects = portal_session.get("attendance_subjects") or []

    # 1. Match by index
    if index is not None:
        try:
            idx = int(index)
            if 0 <= idx < len(attendance_subjects):
                subj = attendance_subjects[idx]
                s_code = str(subj.get("subjectCode") or subj.get("courseCode") or "").strip().lower()
                s_name = str(_get_attendance_subject_name(subj) or "").strip().lower()
                s_id = _normalize_subject_id(subj.get("subjectId") or subj.get("subjectID") or subj.get("subject_id"))
                for c in course_data:
                    c_id = _normalize_subject_id(c.get("subjectId") or c.get("subjectID") or c.get("subject_id"))
                    c_code = str(c.get("subjectCode") or c.get("courseCode") or "").strip().lower()
                    c_name = str(c.get("subjectName") or c.get("courseName") or "").strip().lower()
                    if (s_id and c_id and s_id == c_id) or (s_code and c_code and s_code == c_code) or (s_name and c_name and s_name == c_name):
                        return c
            if 0 <= idx < len(course_data):
                return course_data[idx]
        except (ValueError, TypeError):
            pass

    norm_id = _normalize_subject_id(subject_id)
    norm_name = str(subject_name or "").strip().lower()
    norm_code = str(subject_code or "").strip().lower()

    # 2. Match directly in course_data
    for c in course_data:
        c_id = _normalize_subject_id(c.get("subjectId") or c.get("subjectID") or c.get("subject_id"))
        c_enc = str(c.get("encoSubjectwiseStudentId") or "").strip()
        c_code = str(c.get("subjectCode") or c.get("courseCode") or "").strip().lower()
        c_name = str(c.get("subjectName") or c.get("courseName") or "").strip().lower()

        if norm_id and (c_id == norm_id or c_enc == norm_id):
            return c
        if norm_code and c_code and norm_code == c_code:
            return c
        if norm_name and c_name and (norm_name in c_name or c_name in norm_name):
            return c

    # 3. Match via attendance_subjects cross-reference
    if norm_id:
        for subj in attendance_subjects:
            s_id = _normalize_subject_id(subj.get("subjectId") or subj.get("subjectID") or subj.get("subject_id"))
            if s_id == norm_id:
                s_code = str(subj.get("subjectCode") or subj.get("courseCode") or "").strip().lower()
                s_name = str(_get_attendance_subject_name(subj) or "").strip().lower()
                for c in course_data:
                    c_code = str(c.get("subjectCode") or c.get("courseCode") or "").strip().lower()
                    c_name = str(c.get("subjectName") or c.get("courseName") or "").strip().lower()
                    if (s_code and c_code and s_code == c_code) or (s_name and c_name and s_name == c_name):
                        return c

    return None


def _fetch_and_cache_single_subject(details_token, course, index, cookies, portal_session):
    """Fetch attendance records for one course via direct HTTP and deposit into Library."""
    encrypted_id = course.get("encoSubjectwiseStudentId")
    if not encrypted_id:
        return None
    course_data = portal_session.get("course_data") or []
    http_session = portal_session.get("http_session")
    if http_session is not None:
        try:
            detail = _fetch_single_subject_http(encrypted_id, index + 1, course_data, cookies, session=http_session)
        except TypeError:
            detail = _fetch_single_subject_http(encrypted_id, index + 1, course_data, cookies)
    else:
        detail = _fetch_single_subject_http(encrypted_id, index + 1, course_data, cookies)
    if detail:
        subject_id = _normalize_subject_id(course.get("subjectId") or course.get("subjectID") or course.get("subject_id"))
        detail["subject_id"] = subject_id or encrypted_id
        detail["enco_id"] = encrypted_id
        detail["index"] = index
        set_cached_subject(
            details_token,
            detail,
            subject_id=subject_id,
            enco_id=encrypted_id,
            index=index,
            subject_name=detail.get("subject_name"),
        )
        return detail
    return None


def get_single_subject_detail(details_token, index):
    """Fetch attendance records for a single subject on demand (lazy loading)."""
    if not details_token:
        raise PortalUnavailableError("Subject attendance data is not available for this session.")

    # 1. Check Library first by index
    cached = get_cached_subject(details_token, index)
    if cached:
        return cached

    # If all subjects were already fetched, check _SUBJECT_DETAILS_CACHE
    all_cached = _SUBJECT_DETAILS_CACHE.get(details_token)
    if all_cached and 0 <= index < len(all_cached):
        set_cached_subject(details_token, all_cached[index], index=index)
        return all_cached[index]

    portal_session = _get_portal_session(details_token)
    if not portal_session:
        raise PortalLoginError("The saved portal session is no longer available. Please log in again.")

    course_data = portal_session.get("course_data") or []
    if not course_data:
        raise PortalUnavailableError("Course data is not available.")

    target_course = _find_course_in_portal_session(portal_session, index=index)
    if not target_course:
        raise PortalUnavailableError(f"Subject index {index} is out of range.")

    c_id = _normalize_subject_id(target_course.get("subjectId") or target_course.get("subjectID") or target_course.get("subject_id"))
    c_enc = target_course.get("encoSubjectwiseStudentId")
    if c_id:
        cached = get_cached_subject(details_token, c_id)
        if cached:
            set_cached_subject(details_token, cached, index=index)
            return cached
    if c_enc:
        cached = get_cached_subject(details_token, c_enc)
        if cached:
            set_cached_subject(details_token, cached, index=index)
            return cached

    cookies = portal_session.get("cookies")
    if not cookies and portal_session.get("storage_state"):
        cookies = _extract_cookies_dict(portal_session["storage_state"])

    detail = _fetch_and_cache_single_subject(details_token, target_course, index, cookies, portal_session)
    if detail:
        return detail

    raise PortalUnavailableError("Could not retrieve details for this subject.")


def load_subject_details(details_token):
    """Load all subject-wise attendance into the Library, fetching only missing subjects."""
    if not details_token:
        raise PortalUnavailableError(
            "Subject attendance data is not available for this session."
        )

    portal_session = _get_portal_session(details_token)
    if not portal_session:
        raise PortalLoginError(
            "The saved portal session is no longer available. Please log in again."
        )

    course_data = portal_session.get("course_data") or []
    if not course_data:
        cached = _SUBJECT_DETAILS_CACHE.get(details_token)
        if cached:
            return cached
        raise PortalUnavailableError("Course data is not available.")

    cookies = portal_session.get("cookies")
    if not cookies and portal_session.get("storage_state"):
        cookies = _extract_cookies_dict(portal_session["storage_state"])

    # Check which courses are not yet in the Library
    missing_tasks = []
    for idx, course in enumerate(course_data):
        c_id = _normalize_subject_id(course.get("subjectId") or course.get("subjectID") or course.get("subject_id"))
        c_enc = course.get("encoSubjectwiseStudentId")
        cached = (get_cached_subject(details_token, idx) or
                  (get_cached_subject(details_token, c_id) if c_id else None) or
                  (get_cached_subject(details_token, c_enc) if c_enc else None))
        if not cached and c_enc:
            missing_tasks.append((idx, course, c_enc))

    if missing_tasks and cookies:
        print(f"[LIBRARY] Fetching {len(missing_tasks)} missing subjects into Library in parallel...", flush=True)
        from concurrent.futures import ThreadPoolExecutor, as_completed
        worker_count = min(len(missing_tasks), 6)
        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            future_to_task = {
                executor.submit(_fetch_and_cache_single_subject, details_token, course, idx, cookies, portal_session): (idx, course)
                for idx, course, _ in missing_tasks
            }
            for future in as_completed(future_to_task):
                try:
                    future.result()
                except Exception as e:
                    print(f"[LIBRARY] Worker error fetching subject: {e}", flush=True)

    results = []
    for idx, course in enumerate(course_data):
        c_id = _normalize_subject_id(course.get("subjectId") or course.get("subjectID") or course.get("subject_id"))
        c_enc = course.get("encoSubjectwiseStudentId")
        cached = (get_cached_subject(details_token, idx) or
                  (get_cached_subject(details_token, c_id) if c_id else None) or
                  (get_cached_subject(details_token, c_enc) if c_enc else None))
        if cached:
            results.append(cached)

    if results:
        _SUBJECT_DETAILS_CACHE[details_token] = results
        return results

    if portal_session.get("storage_state"):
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
                for idx, detail in enumerate(subject_details):
                    set_cached_subject(details_token, detail, index=idx, subject_name=detail.get("subject_name"))
                _SUBJECT_DETAILS_CACHE[details_token] = subject_details
                return subject_details
            except Exception as e:
                print("Could not load subject-wise attendance via browser:", e, flush=True)
                raise PortalUnavailableError(
                    "The portal did not return subject-wise attendance data."
                )
            finally:
                if browser is not None:
                    try:
                        browser.close()
                    except Exception:
                        pass

    raise PortalUnavailableError("The portal did not return subject-wise attendance data.")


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
    http_session = portal_session.get("http_session")
    if http_session or cookies:
        try:
            timetable_payload = _http_get_json(
                f"{NIET_BASE_URL}/stu_getTodaysScheduleForStudentLoggedIn.json",
                params={"date": target_date.strftime("%b %d,%Y")},
                cookies=cookies,
                timeout=12,
                session=http_session,
            )
            if timetable_payload is not None:
                print(f"[FAST API] Timetable retrieved via direct HTTP in ~40ms.", flush=True)
        except PortalLoginError:
            raise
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
    """Return attendance and timetable data for a selected date using targeted timetable-first loading."""
    target_date = target_date or date.today()
    cache_key = (details_token, target_date.isoformat())
    if cache_key in _TODAY_ATTENDANCE_CACHE:
        return _TODAY_ATTENDANCE_CACHE[cache_key]

    portal_session = _get_portal_session(details_token)
    if not portal_session:
        raise PortalLoginError("The saved portal session is no longer available. Please log in again.")

    cookies = portal_session.get("cookies")
    if not cookies and portal_session.get("storage_state"):
        cookies = _extract_cookies_dict(portal_session["storage_state"])

    # Step 1: Timetable First (~40ms)
    try:
        schedule = load_today_schedule(details_token, target_date)
    except PortalLoginError:
        raise
    except PortalUnavailableError as error:
        print(f"Timetable unavailable for {target_date.isoformat()}; will fallback to existing records: {error}", flush=True)
        schedule = []

    # Step 2: Extract distinct scheduled subjects
    scheduled_courses = []
    if schedule:
        seen_ids = set()
        for item in schedule:
            s_id = _normalize_subject_id(item.get("subject_id"))
            s_name = item.get("subject")
            s_code = item.get("code")
            lookup_key = s_id or s_code or s_name
            if lookup_key and lookup_key not in seen_ids:
                seen_ids.add(lookup_key)
                course = _find_course_in_portal_session(portal_session, subject_id=s_id, subject_name=s_name, subject_code=s_code)
                if course and course not in scheduled_courses:
                    scheduled_courses.append(course)

    # Step 3: Targeted Subject Fetch (~100ms) - only fetch scheduled subjects if missing from Library
    today_subjects = []
    if scheduled_courses:
        missing_courses = []
        for course in scheduled_courses:
            c_id = _normalize_subject_id(course.get("subjectId") or course.get("subjectID") or course.get("subject_id"))
            c_enc = course.get("encoSubjectwiseStudentId")
            cached = ((get_cached_subject(details_token, c_id) if c_id else None) or
                      (get_cached_subject(details_token, c_enc) if c_enc else None))
            if cached:
                today_subjects.append(cached)
            elif c_enc:
                missing_courses.append(course)

        if missing_courses and cookies:
            print(f"[TODAY] Targeted fetch: fetching {len(missing_courses)} scheduled subjects into Library...", flush=True)
            from concurrent.futures import ThreadPoolExecutor, as_completed
            worker_count = min(len(missing_courses), 4)
            with ThreadPoolExecutor(max_workers=worker_count) as executor:
                future_to_course = {
                    executor.submit(_fetch_and_cache_single_subject, details_token, course, 0, cookies, portal_session): course
                    for course in missing_courses
                }
                for future in as_completed(future_to_course):
                    try:
                        res = future.result()
                        if res:
                            today_subjects.append(res)
                    except Exception as e:
                        print(f"[TODAY] Worker error fetching scheduled subject: {e}", flush=True)
    else:
        # Fallback: if no timetable slots (e.g. weekend/Sunday/holiday), use existing Library records without heavy network calls
        today_subjects = get_all_cached_subjects(details_token)

    # Map subject names to normalized IDs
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

    for detail in today_subjects:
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
                "subject_id": attendance_subject_ids.get(str(subject_name).strip(), "") or str(detail.get("subject_id") or ""),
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

    no_classes = len(day_classes) == 0 and len(schedule) == 0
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
        "no_classes": no_classes,
        "message": "No classes scheduled for today." if no_classes else "",
    }
    _TODAY_ATTENDANCE_CACHE[cache_key] = result
    return result


def get_previous_teaching_day(details_token):
    """Return the latest teaching-day journey before today with recorded attendance."""
    if not details_token:
        raise PortalUnavailableError("Session is not available.")

    cache_key = (details_token, "previous")
    if cache_key in _TODAY_ATTENDANCE_CACHE:
        return _TODAY_ATTENDANCE_CACHE[cache_key]

    today = date.today()
    from academic_calendar import TEACHING_DAYS

    calendar_dates = sorted([
        date.fromisoformat(value)
        for value in TEACHING_DAYS
        if date.fromisoformat(value) < today
    ], reverse=True)

    # Fills Library to 100% by fetching any missing subjects
    recorded_dates = set()
    try:
        all_subjects = load_subject_details(details_token)
        for detail in all_subjects:
            for rec in detail.get("records") or []:
                if isinstance(rec, dict):
                    d = _parse_portal_date(rec.get("Date"))
                    if d and d < today:
                        recorded_dates.add(d)
    except Exception as e:
        print(f"[PREVIOUS DAY] Warning while scanning recorded dates: {e}", flush=True)

    target_date = None
    if recorded_dates:
        target_date = max(recorded_dates)
    elif calendar_dates:
        target_date = calendar_dates[0]
    else:
        raise PortalUnavailableError("No previous teaching day is available.")

    result = get_today_attendance_details(details_token, target_date)
    # Strictly display-only historical data
    result_copy = dict(result)
    result_copy["is_today"] = False
    result_copy["date_label"] = result.get("date_display")
    _TODAY_ATTENDANCE_CACHE[cache_key] = result_copy
    return result_copy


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
