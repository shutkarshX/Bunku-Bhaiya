from datetime import date
import json

from flask import Blueprint, redirect, request, session

from bunk_calculator import (
    CHECKPOINTS,
    run_phase_1,
)
from helpers import (
    DEFAULT_SELECTED_LEAVES,
    empty_attendance,
    get_pending_event,
    get_planner_target,
    get_planner_token,
    get_requested_leave_classes,
    get_user_attendance,
    get_user_leaves,
    render_dashboard,
    save_planner_target,
    save_user_event,
    save_user_leaves,
)
from portal import (
    PortalLoginError,
    PortalUnavailableError,
    get_today_attendance,
)
from scenario_engine import (
    calculate_date_selection_scenario,
    calculate_safe_leaves_scenario,
    calculate_target_scenario,
    calculate_today_scenario,
)

scenarios_bp = Blueprint("scenarios", __name__)


@scenarios_bp.route("/load-planner", methods=["POST"])
def load_planner():
    """Load subject-wise data for planning, gracefully continuing even if portal session timed out."""
    attendance_data = get_user_attendance()
    if not attendance_data.get("subjects"):
        return render_dashboard(empty_attendance(), page="what_if")

    token = get_planner_token(attendance_data)
    today_logged = 0
    remaining_today = 0

    if token:
        try:
            today_logged, remaining_today = get_today_attendance(token)
        except Exception as e:
            print(f"[PLANNER] Note: Live portal session inactive, continuing with saved attendance: {e}", flush=True)
            today_logged = 0
            remaining_today = 0

    subjects = attendance_data.get("subjects") or []
    if subjects:
        subjects[0]["_bunkmaster_today_logged"] = today_logged
        subjects[0]["_bunkmaster_remaining_today"] = remaining_today
        attendance_data["subjects"] = subjects
        session["attendance_data"] = attendance_data
        session["planner_loaded"] = True
        session["planner_choice_made"] = False
        session.pop("planner_event_checked", None)
        session.pop("pending_event", None)

        if remaining_today <= 0:
            session["planner_event_checked"] = True

        session.modified = True

    next_target = request.form.get("next", "/what-if")
    if next_target and "#" not in next_target and "scenario=" in next_target:
        next_target = f"{next_target}#what-if-planner-section"
    return redirect(next_target)


def handle_checkpoint_submission(checkpoint_index):
    """Apply one checkpoint leave submission using the shared checkpoint flow."""
    attendance_data = get_user_attendance()
    selected_leaves = get_user_leaves()
    form_step = checkpoint_index + 1
    checkpoint_key = CHECKPOINTS[checkpoint_index][1].strftime("%Y-%m-%d")

    selected_leaves[checkpoint_key] = get_requested_leave_classes(
        request.form,
        form_step,
    )
    save_user_leaves(selected_leaves)
    session["planner_choice_made"] = True
    session.modified = True

    next_index = checkpoint_index + 1
    if next_index < len(CHECKPOINTS):
        session["sessional_step"] = next_index + 1
        session.modified = True
        return redirect("/what-if?scenario=sessional#sessional-active-form")

    session["sessional_step"] = 4
    session.modified = True

    # Keep the user inside Scenario 2 after the final checkpoint.
    # Redirecting also makes /what-if?scenario=sessional the single source
    # of truth for rendering the completed planner state.
    return redirect("/what-if?scenario=sessional#scenario-result")


@scenarios_bp.route("/event", methods=["POST"])
def save_event():
    """Save today's optional event as a planning-only pending attendance."""
    attendance_data = get_user_attendance()
    if not attendance_data.get("subjects") or not session.get("planner_loaded", False):
        return render_dashboard(attendance_data, portal_error="unavailable", page="what_if")

    action = request.form.get("event_action")
    if action == "none":
        # Explicitly record the user's "No event today" decision.
        save_user_event(None)
        session["planner_event_checked"] = True
        session.modified = True
        return_to = request.form.get("return_to", "/what-if")
        if return_to and "#" not in return_to and "scenario=" in return_to:
            return_to = f"{return_to}#what-if-planner-section"
        return redirect(return_to)
    elif action == "save":
        try:
            classes = int(request.form.get("event_classes", 0) or 0)
        except (TypeError, ValueError):
            classes = 0

        today_remaining = 0
        subjects = attendance_data.get("subjects") or []
        if subjects:
            try:
                today_remaining = int(
                    subjects[0].get("_bunkmaster_remaining_today", 0) or 0
                )
            except (TypeError, ValueError):
                today_remaining = 0

        classes = min(max(0, classes), max(0, today_remaining))
        attended = request.form.get("event_attended") == "yes"

        if classes <= 0:
            save_user_event(None)
        else:
            save_user_event({
                "date": date.today().isoformat(),
                "classes": classes,
                "attended": attended,
            })
    else:
        return render_dashboard(attendance_data, portal_error="unavailable")

    session["planner_event_checked"] = True
    session.modified = True

    # Redirect after the event decision so the planner route becomes the
    # single source of truth for the next screen/state.
    return_to = request.form.get("return_to", "/what-if")
    if return_to and "#" not in return_to and "scenario=" in return_to:
        return_to = f"{return_to}#what-if-planner-section"
    return redirect(return_to)


@scenarios_bp.route("/planner-target", methods=["POST"])
def planner_target():
    attendance_data = get_user_attendance()
    if not attendance_data.get("subjects") or not session.get("planner_loaded", False):
        return redirect("/")

    return_to = request.form.get("return_to", "/what-if?scenario=sessional")
    if return_to and "#" not in return_to:
        return_to = f"{return_to}#sessional-active-form"

    if not save_planner_target(request.form.get("target_attendance")):
        return redirect(return_to)

    return redirect(return_to)


@scenarios_bp.route("/scenario/today", methods=["POST"])
def today_scenario():
    """Calculate a planning-only projection for today's remaining classes."""
    attendance_data = get_user_attendance()
    if not attendance_data.get("subjects") or not session.get("planner_loaded", False):
        return redirect("/what-if?scenario=today")

    if not session.get("planner_event_checked", False):
        return redirect("/what-if?scenario=today")
    result = calculate_today_scenario(
        attendance_data,
        get_pending_event(),
        request.form.get("attended", 0),
        request.form.get("leave", 0),
    )
    session["today_scenario_result"] = result
    session.modified = True
    return redirect("/what-if?scenario=today#scenario-result")


@scenarios_bp.route("/what-if")
def what_if_page():
    """Show the What-If scenario selector and the selected scenario flow."""
    attendance_data = get_user_attendance()
    if not attendance_data.get("subjects"):
        return render_dashboard(attendance_data, page="what_if")

    phase_1_result = None
    if (
        session.get("planner_loaded", False)
        and session.get("planner_event_checked", False)
        and get_planner_target() is not None
    ):
        phase_1_result = run_phase_1(
            attendance_data,
            get_user_leaves(),
            get_pending_event(),
            get_planner_target(),
        )

    return render_dashboard(
        attendance_data,
        phase_1_result,
        page="what_if",
    )


@scenarios_bp.route("/scenario/until-date", methods=["POST"])
def until_date_scenario():
    attendance_data = get_user_attendance()
    if not attendance_data.get("subjects"):
        return render_dashboard(empty_attendance(), portal_error="expired", page="what_if")
    if not session.get("planner_loaded", False):
        return redirect("/what-if?scenario=until-date")
    if not session.get("planner_event_checked", False):
        return redirect("/what-if?scenario=until-date")

    try:
        plan = json.loads(request.form.get("plan", "{}") or "{}")
    except (TypeError, ValueError):
        plan = {}

    custom_teaching_days = None
    custom_days_raw = request.form.get("custom_teaching_days")
    if custom_days_raw:
        try:
            custom_teaching_days = json.loads(custom_days_raw)
            if isinstance(custom_teaching_days, list):
                session["custom_teaching_days"] = custom_teaching_days
        except (TypeError, ValueError):
            pass
    elif "custom_teaching_days" in session:
        custom_teaching_days = session.get("custom_teaching_days")

    result = calculate_date_selection_scenario(
        attendance_data,
        get_pending_event(),
        plan,
        custom_teaching_days=custom_teaching_days,
    )
    session["until_date_scenario"] = result
    session.modified = True
    return redirect("/what-if?scenario=until-date#scenario-result")


@scenarios_bp.route("/scenario/target", methods=["POST"])
def target_scenario():
    attendance_data = get_user_attendance()
    if not attendance_data.get("subjects"):
        return render_dashboard(empty_attendance(), portal_error="expired", page="what_if")
    if not session.get("planner_loaded", False):
        return redirect("/what-if?scenario=target")
    if not session.get("planner_event_checked", False):
        return redirect("/what-if?scenario=target")
    pending_event = get_pending_event()
    raw_target = request.form.get("target_attendance", 75)
    result = calculate_target_scenario(attendance_data, pending_event, raw_target)
    session["target_scenario"] = result
    session.modified = True
    return redirect("/what-if?scenario=target#scenario-result")


@scenarios_bp.route("/scenario/safe-leaves", methods=["POST"])
def safe_leaves_scenario():
    attendance_data = get_user_attendance()
    if not attendance_data.get("subjects"):
        return render_dashboard(empty_attendance(), portal_error="expired", page="what_if")
    if not session.get("planner_loaded", False):
        return redirect("/what-if?scenario=safe-leaves")
    if not session.get("planner_event_checked", False):
        return redirect("/what-if?scenario=safe-leaves")
    result = calculate_safe_leaves_scenario(
        attendance_data,
        get_pending_event(),
        request.form.get("target_attendance", 75),
    )
    session["safe_leaves_scenario"] = result
    session.modified = True
    return redirect("/what-if?scenario=safe-leaves#scenario-result")


@scenarios_bp.route("/what-if/today")
def today_scenario_page():
    """Compatibility route for the Today scenario."""
    return redirect("/what-if?scenario=today")


@scenarios_bp.route("/sessional")
def sessional_scenario_page():
    """Compatibility route for the Sessional scenario."""
    return redirect("/what-if?scenario=sessional")


@scenarios_bp.route("/sessional-1", methods=["POST"])
def sessional_1():
    return handle_checkpoint_submission(0)


@scenarios_bp.route("/sessional-2", methods=["POST"])
def sessional_2():
    return handle_checkpoint_submission(1)


@scenarios_bp.route("/sessional-3", methods=["POST"])
def sessional_3():
    return handle_checkpoint_submission(2)


@scenarios_bp.route("/scenario/reset", methods=["POST", "GET"])
def reset_scenario():
    """Reset calculation projections while strictly preserving today's event check."""
    target = (request.args.get("scenario") or request.form.get("scenario") or "").strip().lower()
    return_to = request.args.get("return_to") or request.form.get("return_to")

    if target == "today":
        session.pop("today_scenario_result", None)
    elif target == "target":
        session.pop("target_scenario", None)
    elif target == "safe-leaves":
        session.pop("safe_leaves_scenario", None)
    elif target == "until-date":
        session.pop("until_date_scenario", None)
        session.pop("custom_teaching_days", None)
    elif target == "sessional":
        session.pop("sessional_step", None)
        save_user_leaves(dict(DEFAULT_SELECTED_LEAVES))
        session.pop("planner_target_attendance", None)
        session["planner_choice_made"] = False
    else:
        # Reset all calculation projections
        session.pop("today_scenario_result", None)
        session.pop("target_scenario", None)
        session.pop("safe_leaves_scenario", None)
        session.pop("until_date_scenario", None)
        session.pop("custom_teaching_days", None)
        session.pop("sessional_step", None)
        save_user_leaves(dict(DEFAULT_SELECTED_LEAVES))
        session.pop("planner_target_attendance", None)
        session["planner_choice_made"] = False

    # NOTE: planner_event_checked and pending_event are preserved untouched
    session.modified = True

    if return_to:
        if "#" not in return_to and "scenario=" in return_to:
            return_to = f"{return_to}#what-if-planner-section"
        return redirect(return_to)
    if target in ("today", "sessional", "until-date", "target", "safe-leaves"):
        return redirect(f"/what-if?scenario={target}#what-if-planner-section")
    return redirect("/what-if")
