from datetime import date
from flask import Blueprint, jsonify, redirect, request, session

from helpers import (
    ensure_active_portal_token,
    get_planner_token,
    get_user_attendance,
    render_dashboard,
)
from portal import (
    PortalLoginError,
    PortalUnavailableError,
    get_attendance_for_date,
    get_previous_teaching_day,
    get_single_subject_detail,
    get_today_attendance_details,
    load_subject_details,
)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def dashboard():
    attendance_data = get_user_attendance()
    return render_dashboard(attendance_data, page="home")


@dashboard_bp.route("/planner")
def planner_page():
    """Compatibility route; planner setup now lives inside What-If scenarios."""
    return redirect("/what-if")


@dashboard_bp.route("/subjects")
def subjects_page():
    """Show subject-wise attendance using lazy on-demand details."""
    attendance_data = get_user_attendance()
    if not attendance_data.get("subjects"):
        return render_dashboard(attendance_data, page="subjects")

    return render_dashboard(attendance_data, page="subjects")


@dashboard_bp.route("/subject-details/<int:index>")
def subject_details_endpoint(index):
    """Lazy-load attendance records for one subject on demand."""
    attendance_data = get_user_attendance()
    token = get_planner_token(attendance_data)
    if not token:
        token = ensure_active_portal_token(attendance_data)
    if not token:
        return jsonify({"error": "The session has expired. Please log in again.", "expired": True}), 401

    try:
        detail = get_single_subject_detail(token, index)
        return jsonify({
            "success": True,
            "subject_name": detail.get("subject_name", ""),
            "records": detail.get("records", []),
        })
    except PortalLoginError:
        token = ensure_active_portal_token(None)
        if token:
            try:
                detail = get_single_subject_detail(token, index)
                return jsonify({
                    "success": True,
                    "subject_name": detail.get("subject_name", ""),
                    "records": detail.get("records", []),
                })
            except Exception:
                pass
        return jsonify({"error": "The session has expired. Please log in again.", "expired": True}), 401
    except PortalUnavailableError as e:
        if "no longer available" in str(e).lower() or "log in again" in str(e).lower():
            return jsonify({"error": str(e), "expired": True}), 401
        return jsonify({"error": str(e)}), 503
    except Exception as e:
        return jsonify({"error": "Could not load subject details."}), 500


@dashboard_bp.route("/attendance-by-date")
def attendance_by_date():
    """Return date-specific attendance without changing planner state."""
    attendance_data = get_user_attendance()
    token = get_planner_token(attendance_data)
    if not token:
        token = ensure_active_portal_token(attendance_data)
    if not token:
        return jsonify({"error": "Attendance session is not available.", "session_expired": True}), 401
    selected_date = request.args.get("date", "").strip()
    if not selected_date:
        return jsonify({"error": "Choose a date."}), 400
    try:
        return jsonify(get_attendance_for_date(token, selected_date))
    except PortalLoginError as error:
        token = ensure_active_portal_token(None)
        if token:
            try:
                return jsonify(get_attendance_for_date(token, selected_date))
            except Exception:
                pass
        return jsonify({"error": "Portal session expired. Please reconnect.", "session_expired": True}), 401
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except PortalUnavailableError as error:
        print("\nAttendance-by-date load failed\n", error)
        return jsonify({"error": str(error)}), 503
    except Exception as error:
        print("\nUnexpected error in attendance-by-date\n", error)
        return jsonify({"error": "Unable to load attendance for selected date."}), 500


def _sync_today_into_session(today_details):
    """Sync today's class count into session so what-if scenarios share it with 0 extra requests."""
    attendance_data = session.get("attendance_data")
    if attendance_data and attendance_data.get("subjects"):
        subjects = attendance_data["subjects"]
        if subjects and isinstance(subjects[0], dict):
            subjects[0]["_bunkmaster_today_logged"] = today_details.get("logged", 0)
            subjects[0]["_bunkmaster_remaining_today"] = today_details.get("remaining", 0)
            session["attendance_data"] = attendance_data
            session["planner_loaded"] = True
            if today_details.get("remaining", 0) <= 0:
                session["planner_event_checked"] = True
            session.modified = True


@dashboard_bp.route("/today-attendance")
def today_attendance():
    """Return today's journey or the previous teaching day's history."""
    attendance_data = get_user_attendance()
    token = ensure_active_portal_token(attendance_data)
    if not token:
        return jsonify({"error": "Attendance session is not available.", "session_expired": True}), 401
    try:
        if request.args.get("date") == "previous":
            return jsonify(get_previous_teaching_day(token))
        today_details = get_today_attendance_details(token)
        _sync_today_into_session(today_details)
        return jsonify(today_details)
    except PortalLoginError as e:
        print("\nAttendance journey portal login error:", e, flush=True)
        # Invalidate dead portal session from memory
        from portal.cache import clear_portal_session
        clear_portal_session(token)
        # Try silent background auto-auth if credentials are saved
        reauth_token = ensure_active_portal_token(None)
        if reauth_token:
            try:
                if request.args.get("date") == "previous":
                    return jsonify(get_previous_teaching_day(reauth_token))
                today_details = get_today_attendance_details(reauth_token)
                _sync_today_into_session(today_details)
                return jsonify(today_details)
            except Exception:
                pass
        return jsonify({"error": "College portal session inactive. Please reconnect.", "session_expired": True}), 401
    except Exception as e:
        print("\nAttendance journey non-auth notice (safe fallback):", e, flush=True)
        # Timetable or network notice — DO NOT declare session expired! Return clean empty schedule with 200
        target_date = date.today()
        formatted_date = target_date.strftime("%A, %d %B %Y")
        return jsonify({
            "date": target_date.isoformat(),
            "is_today": True,
            "date_label": f"Today · {target_date.strftime('%d %B %Y')}",
            "date_display": formatted_date,
            "present": 0,
            "absent": 0,
            "logged": 0,
            "remaining": 0,
            "classes": [],
            "schedule": [],
            "no_classes": True,
            "message": "No classes scheduled for today.",
        }), 200
