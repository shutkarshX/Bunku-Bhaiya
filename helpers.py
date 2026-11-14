from datetime import date
import json

from flask import render_template, request, session

from academic_calendar import (
    CALENDAR_EVENTS,
    TEACHING_CLASSES_PER_DAY,
    TEACHING_DAYS,
)
from attendance_state import build_attendance_state
from bunk_calculator import (
    CHECKPOINTS,
    days_and_classes_to_classes,
)
from crypto_utils import decrypt_credential, encrypt_credential
from portal import (
    PortalLoginError,
    PortalUnavailableError,
    get_portal_profile,
    get_subject_details,
    is_portal_session_active,
)
from scenario_engine import (
    get_effective_starting_state,
    get_target_capacity,
)

CHECKPOINT_KEYS = tuple(
    checkpoint_date.strftime("%Y-%m-%d")
    for _, checkpoint_date in CHECKPOINTS
)
DEFAULT_SELECTED_LEAVES = {checkpoint: 0 for checkpoint in CHECKPOINT_KEYS}

# Pre-computed static calendar constants (computed once at startup, not on every page render)
SEMESTER_END_DATE = max(date.fromisoformat(value) for value in TEACHING_DAYS).isoformat()
TEACHING_DAYS_JSON = json.dumps(sorted(TEACHING_DAYS))
CALENDAR_EVENTS_JSON = json.dumps(CALENDAR_EVENTS)


def empty_attendance():
    return {
        "subjects": [],
        "total_attended": 0,
        "total_absent": 0,
        "total_classes": 0,
        "overall_percentage": 0,
    }


def get_user_attendance():
    return session.get("attendance_data", empty_attendance())


def get_user_leaves():
    return session.get("selected_leaves", dict(DEFAULT_SELECTED_LEAVES))


def get_pending_event():
    event = session.get("pending_event")
    return event if isinstance(event, dict) else None


def save_user_event(event):
    if event is None:
        session.pop("pending_event", None)
    else:
        session["pending_event"] = event
    session.modified = True


def save_user_leaves(leaves):
    session["selected_leaves"] = leaves
    session.modified = True


def get_planner_target():
    return session.get("planner_target_attendance")


def save_planner_target(value):
    try:
        target = int(value)
    except (TypeError, ValueError):
        return False
    if target < 1 or target > 99:
        return False
    session["planner_target_attendance"] = target
    session.modified = True
    return True


def get_today_scenario_result():
    result = session.get("today_scenario_result")
    return result if isinstance(result, dict) else None


def get_planner_token(attendance_data):
    subjects = attendance_data.get("subjects") or []
    if not subjects:
        return None
    return subjects[0].get("_bunkmaster_subject_details_token")


def ensure_active_portal_token(attendance_data=None):
    """Ensure there is an active portal session token in memory.
    If the in-memory token expired or server restarted, attempt silent background re-login
    on the student's behalf using the encrypted credential stored in the session cookie.
    """
    if attendance_data is None:
        attendance_data = get_user_attendance()

    token = get_planner_token(attendance_data)
    if token and is_portal_session_active(token):
        return token

    # Token is inactive, expired, or missing. Check if we have saved credentials to sign in on their behalf!
    username = session.get("portal_username")
    enc_pw = session.get("portal_auth_enc")

    if not username or not enc_pw:
        return None

    password = decrypt_credential(enc_pw)
    if not password:
        return None

    try:
        print(f"[AUTO-AUTH] College portal session inactive. Silently signing in on behalf of {username}...", flush=True)
        from portal import get_attendance
        new_subjects = get_attendance(username, password)
        if new_subjects:
            state = build_attendance_state({"subjects": new_subjects})
            updated_data = {
                "subjects": new_subjects,
                "total_attended": state["portal"]["present"],
                "total_absent": state["portal"]["absent"],
                "total_classes": state["portal"]["total"],
                "overall_percentage": state["portal"]["percentage"],
            }
            session["attendance_data"] = updated_data
            session.modified = True
            new_token = new_subjects[0].get("_bunkmaster_subject_details_token")
            print(f"[AUTO-AUTH] Successfully re-authenticated on behalf of {username}! New token: {new_token}", flush=True)
            return new_token
    except PortalLoginError as ple:
        print(f"[AUTO-AUTH] Silent login failed (password changed or invalid): {ple}", flush=True)
        session.pop("portal_auth_enc", None)
        session.modified = True
        return None
    except Exception as err:
        print(f"[AUTO-AUTH] Unexpected error during silent login: {err}", flush=True)
        return None

    return None


def ensure_planner_initialized():
    """Ensure the planner has today's class context loaded so effective attendance
    and today's event check are shared seamlessly across all what-if scenarios.
    """
    if session.get("planner_loaded", False):
        return
    attendance_data = get_user_attendance()
    subjects = attendance_data.get("subjects") or []
    if not subjects:
        return

    # 1. If subjects already have today's remaining count (e.g. from /today-attendance or /load-planner)
    if "_bunkmaster_remaining_today" in subjects[0]:
        session["planner_loaded"] = True
        if subjects[0].get("_bunkmaster_remaining_today", 0) <= 0:
            session["planner_event_checked"] = True
        session.modified = True
        return

    token = get_planner_token(attendance_data)
    today_iso = date.today().isoformat()

    # 2. Check if today's attendance is already cached in memory
    from portal.cache import _TODAY_ATTENDANCE_CACHE
    cache_key = (token, today_iso)
    if token and cache_key in _TODAY_ATTENDANCE_CACHE:
        cached = _TODAY_ATTENDANCE_CACHE[cache_key]
        today_logged = cached.get("logged", 0)
        remaining_today = cached.get("remaining", 0)
    else:
        # 3. Otherwise, fetch today's attendance once from the portal
        active_token = ensure_active_portal_token(attendance_data)
        today_logged = 0
        remaining_today = 0
        if active_token:
            try:
                from portal import get_today_attendance
                today_logged, remaining_today = get_today_attendance(active_token)
            except Exception as e:
                print(f"[PLANNER] Note: Portal unavailable, continuing with 0 remaining: {e}", flush=True)
                today_logged = 0
                remaining_today = 0

    subjects[0]["_bunkmaster_today_logged"] = today_logged
    subjects[0]["_bunkmaster_remaining_today"] = remaining_today
    attendance_data["subjects"] = subjects
    session["attendance_data"] = attendance_data
    session["planner_loaded"] = True
    if remaining_today <= 0:
        session["planner_event_checked"] = True
    session.modified = True


def get_dashboard_step(phase_1_result):
    active_index = phase_1_result.get("active_checkpoint_index") if phase_1_result else None
    min_step = (active_index + 1) if active_index is not None else 4
    saved_step = session.get("sessional_step")
    if isinstance(saved_step, int) and min_step <= saved_step <= 4:
        return saved_step
    return min_step


def get_requested_leave_classes(form, step):
    try:
        days = int(form.get(f"leave_{step}_days", 0))
    except (TypeError, ValueError):
        days = 0
    try:
        classes = int(form.get(f"leave_{step}_classes", 0))
    except (TypeError, ValueError):
        classes = 0
    return days_and_classes_to_classes(days, classes)


def build_checkpoint_tracker_data(phase_1_result=None, choice_made=False):
    current_date = date.today()

    if phase_1_result:
        source = phase_1_result.get("checkpoints", [])
        active_index = phase_1_result.get("active_checkpoint_index")
        return [
            {
                "checkpoint": item.get("checkpoint", ""),
                "state_class": (
                    "passed"
                    if item.get("is_completed")
                    else "current"
                    if index == active_index
                    else "upcoming"
                ),
                "icon": (
                    "✓"
                    if item.get("is_completed")
                    else "●"
                    if index == active_index
                    else "○"
                ),
                "label": (
                    "Passed"
                    if item.get("is_completed")
                    else "Current"
                    if index == active_index
                    else "Upcoming"
                ),
                "show_projection": (
                    choice_made
                    and index == active_index
                    and not item.get("is_completed")
                ),
                "starting_percentage": item.get("starting_percentage", 0),
                "projected_percentage": item.get("requested_projected_percentage", 0),
                "projected_attended": item.get("requested_projected_attended", 0),
                "projected_total": item.get("requested_projected_total", 0),
            }
            for index, item in enumerate(source)
        ]

    active_index = next(
        (
            index
            for index, (_, checkpoint_date) in enumerate(CHECKPOINTS)
            if current_date < checkpoint_date
        ),
        None,
    )
    return [
        {
            "checkpoint": checkpoint_name,
            "state_class": (
                "passed"
                if current_date >= checkpoint_date
                else "current"
                if index == active_index
                else "upcoming"
            ),
            "icon": (
                "✓"
                if current_date >= checkpoint_date
                else "●"
                if index == active_index
                else "○"
            ),
            "label": (
                "Passed"
                if current_date >= checkpoint_date
                else "Current"
                if index == active_index
                else "Upcoming"
            ),
            "show_projection": False,
            "projected_percentage": 0,
            "projected_attended": 0,
            "projected_total": 0,
        }
        for index, (checkpoint_name, checkpoint_date) in enumerate(CHECKPOINTS)
    ]


def render_dashboard(
    attendance_data,
    phase_1=None,
    portal_error=None,
    calculator_step=None,
    page="home",
):
    if phase_1 is None:
        calculator_step = 0
    elif calculator_step is None:
        calculator_step = get_dashboard_step(phase_1)

    attendance = dict(attendance_data)
    token = get_planner_token(attendance)
    attendance["subject_details"] = get_subject_details(token)
    current_state = build_attendance_state(attendance)

    effective_start = get_effective_starting_state(attendance, get_pending_event())

    return render_template(
        "dashboard.html",
        attendance=attendance,
        current_state=current_state,
        profile={
            **get_portal_profile(token),
            "username": session.get("portal_username", ""),
            "token": token,
        },
        phase_1=phase_1,
        calculator_step=calculator_step,
        portal_error=portal_error,
        planner_loaded=session.get("planner_loaded", False),
        planner_choice_made=session.get("planner_choice_made", False),
        planner_target_attendance=get_planner_target(),
        planner_target_required=get_planner_target() is None,
        today_scenario=get_today_scenario_result(),
        today_scenario_start=effective_start,
        until_date_scenario=session.get("until_date_scenario"),
        target_scenario=session.get("target_scenario"),
        safe_leaves_scenario=session.get("safe_leaves_scenario"),
        today_date=date.today().isoformat(),
        today_date_display=date.today().strftime("%d %B %Y"),
        today_remaining_classes=effective_start["today_remaining"],
        classes_per_day=TEACHING_CLASSES_PER_DAY,
        semester_end_date=SEMESTER_END_DATE,
        teaching_days_json=TEACHING_DAYS_JSON,
        custom_teaching_days_json=json.dumps(session.get("custom_teaching_days") or []),
        calendar_events_json=CALENDAR_EVENTS_JSON,
        target_capacity=get_target_capacity(attendance, get_pending_event()),
        tracker_checkpoints=build_checkpoint_tracker_data(
            phase_1,
            session.get("planner_choice_made", False),
        ),
        is_portal_session_active=is_portal_session_active(token),
        page=page,
        scenario=request.args.get("scenario") if page == "what_if" else None,
    )
