import json
import os
from datetime import date

from flask import Flask, Response, jsonify, redirect, render_template, request, session, send_file

from portal import (
    get_attendance,
    get_subject_details,
    load_subject_details,
    get_today_attendance,
    get_today_attendance_details,
    get_previous_teaching_day,
    get_attendance_for_date,
    PortalUnavailableError,
    PortalLoginError,
    clear_portal_session,
    get_portal_profile,
    get_profile_photo_response,
)
from bunk_calculator import (
    run_phase_1,
    classes_to_leave_display,
    days_and_classes_to_classes,
    CHECKPOINTS,
)
from attendance_state import build_attendance_state
from academic_calendar import TEACHING_DAYS, TEACHING_CLASSES_PER_DAY, CALENDAR_EVENTS
from clubs import get_club, get_clubs
from events import get_events, get_events_for_club
from event_media import extract_event_image
from event_submissions import create_event_submission
from scenario_engine import (
    calculate_today_scenario, get_effective_starting_state,
    calculate_date_range_scenario, calculate_date_selection_scenario,
    calculate_target_scenario, get_target_capacity,
    calculate_safe_leaves_scenario,
)


app = Flask(__name__)

SECRET_KEY = os.environ.get("SECRET_KEY", "bunkmaster-local-dev-secret-key-replace-in-production")
app.secret_key = SECRET_KEY

app.jinja_env.globals["classes_to_leave_display"] = classes_to_leave_display

CHECKPOINT_KEYS = tuple(
    checkpoint_date.strftime("%Y-%m-%d")
    for _, checkpoint_date in CHECKPOINTS
)
DEFAULT_SELECTED_LEAVES = {checkpoint: 0 for checkpoint in CHECKPOINT_KEYS}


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


def get_dashboard_step(phase_1_result):
    saved_step = session.get("sessional_step")
    if isinstance(saved_step, int) and 1 <= saved_step <= 4:
        return saved_step
    active_index = phase_1_result.get("active_checkpoint_index")
    if active_index is None:
        return 4
    return active_index + 1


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

    return render_template(
        "dashboard.html",
        attendance=attendance,
        current_state=current_state,
        profile={
            **get_portal_profile(token),
            "username": session.get("portal_username", ""),
        },
        phase_1=phase_1,
        calculator_step=calculator_step,
        portal_error=portal_error,
        planner_loaded=session.get("planner_loaded", False),
        planner_choice_made=session.get("planner_choice_made", False),
        planner_target_attendance=get_planner_target(),
        planner_target_required=get_planner_target() is None,
        today_scenario=get_today_scenario_result(),
        today_scenario_start=get_effective_starting_state(attendance, get_pending_event()),
        until_date_scenario=session.get("until_date_scenario"),
        target_scenario=session.get("target_scenario"),
        safe_leaves_scenario=session.get("safe_leaves_scenario"),
        today_date=date.today().isoformat(),
        today_date_display=date.today().strftime("%d %B %Y"),
        today_remaining_classes=get_effective_starting_state(attendance, get_pending_event())["today_remaining"],
        classes_per_day=TEACHING_CLASSES_PER_DAY,
        semester_end_date=max(date.fromisoformat(value) for value in TEACHING_DAYS).isoformat(),
        teaching_days_json=json.dumps(sorted(TEACHING_DAYS)),
        custom_teaching_days_json=json.dumps(session.get("custom_teaching_days") or []),
        calendar_events_json=json.dumps(CALENDAR_EVENTS),
        target_capacity=get_target_capacity(attendance, get_pending_event()),
        tracker_checkpoints=build_checkpoint_tracker_data(
            phase_1,
            session.get("planner_choice_made", False),
        ),
        page=page,
        scenario=request.args.get("scenario") if page == "what_if" else None,
    )


@app.route("/")
def dashboard():
    attendance_data = get_user_attendance()
    return render_dashboard(attendance_data, page="home")


@app.route("/planner")
def planner_page():
    """Compatibility route; planner setup now lives inside What-If scenarios."""
    return redirect("/what-if")


@app.route("/subjects")
def subjects_page():
    """Show subject-wise attendance using the shared server-side cache."""
    attendance_data = get_user_attendance()
    if not attendance_data.get("subjects"):
        return render_dashboard(attendance_data, page="home")

    token = get_planner_token(attendance_data)
    try:
        load_subject_details(token)
    except PortalUnavailableError as e:
        print("\nSubject attendance load failed\n", e)
        return render_dashboard(
            attendance_data,
            portal_error="unavailable",
            page="subjects",
        )

    return render_dashboard(attendance_data, page="subjects")


@app.route("/media/event/<club_slug>/<event_index>")
def event_media_image(club_slug, event_index):
    """Extract and serve the real photograph embedded in an official NIET publication."""
    club = get_club(club_slug)
    if not club:
        return ("", 404)
    try:
        index = int(event_index)
    except (TypeError, ValueError):
        return ("", 404)

    events = club.get("events") or []
    if index < 0 or index >= len(events):
        return ("", 404)

    event = events[index]
    source_url = event.get("media_source_url")
    page_number = event.get("media_page")
    if event.get("media_type") != "publication_image" or not source_url or not page_number:
        return ("", 404)

    try:
        path = extract_event_image(source_url, page_number, f"extractor-v2-{club_slug}-{index}-{source_url}-{page_number}")
    except Exception as exc:
        print("Event media extraction failed:", exc)
        return ("", 404)

    return send_file(path, mimetype="image/jpeg", max_age=86400)


@app.route("/events")
def events_page():
    """Show the TEIN-wide event feed."""
    return render_template("events.html", events=get_events(), page="events")


@app.route("/events/submit", methods=["GET", "POST"])
def submit_event_page():
    """Collect an event lead for verification before publication."""
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        event_date = request.form.get("date", "").strip()
        source_type = request.form.get("source_type", "").strip()

        allowed_sources = {
            "instagram", "whatsapp", "telegram", "poster",
            "word_of_mouth", "club_submission",
            "student_submission", "department_submission",
        }

        if not title or not event_date or source_type not in allowed_sources:
            return render_template(
                "event_submit.html",
                page="events",
                error="Please provide the event title, date, and a valid source.",
                form=request.form,
            ), 400

        submission_id = create_event_submission({
            "title": title,
            "club": request.form.get("club", "").strip(),
            "date": event_date,
            "time": request.form.get("time", "").strip(),
            "venue": request.form.get("venue", "").strip(),
            "description": request.form.get("description", "").strip(),
            "registration_link": request.form.get("registration_link", "").strip(),
            "source_type": source_type,
            "source_reference": request.form.get("source_reference", "").strip(),
            "proof_reference": request.form.get("proof_reference", "").strip(),
            "submitted_by": request.form.get("submitted_by", "").strip(),
        })
        return render_template(
            "event_submit.html",
            page="events",
            submitted=True,
            submission_id=submission_id,
        )

    return render_template("event_submit.html", page="events", form={})


@app.route("/clubs")
def clubs_page():
    """Show the TEIN club directory."""
    clubs = get_clubs()
    categories = sorted({club.get("category", "Student Club") for club in clubs})
    return render_template(
        "clubs.html",
        clubs=clubs,
        categories=categories,
        page="clubs",
    )


@app.route("/clubs/<slug>")
def club_detail_page(slug):
    """Show one club from the TEIN club directory."""
    club = get_club(slug)
    if club is None:
        return render_template(
            "clubs.html",
            clubs=get_clubs(),
            page="clubs",
            club_not_found=True,
        ), 404
    return render_template("club_detail.html", club=club, events=get_events_for_club(slug), page="clubs")


@app.route("/get-attendance", methods=["POST"])
def get_attendance_page():
    username = request.form.get("username")
    password = request.form.get("password")

    print("\n[LOGIN] POST /get-attendance received", flush=True)
    print("[LOGIN] Username:", username or "<missing>", flush=True)
    print("[LOGIN] Password supplied:", bool(password), flush=True)
    print("[LOGIN] Starting attendance retrieval...", flush=True)

    if not username or not password:
        print("[LOGIN] Missing username or password; refusing portal request.", flush=True)
        return render_dashboard(empty_attendance(), portal_error="login")

    try:
        subjects = get_attendance(username, password)
    except PortalUnavailableError as e:
        print("\nNIET PORTAL UNAVAILABLE\n", e)
        return render_dashboard(empty_attendance(), portal_error="unavailable")
    except PortalLoginError as e:
        print("\nNIET LOGIN FAILED\n", e)
        return render_dashboard(empty_attendance(), portal_error="login")
    except Exception as e:
        print("\nUnexpected portal error:\n", e)
        return render_dashboard(empty_attendance(), portal_error="unavailable")

    if not subjects:
        print("No attendance data was returned.")
        return render_dashboard(empty_attendance(), portal_error="unavailable")

    state = build_attendance_state({"subjects": subjects})
    attendance_data = {
        "subjects": subjects,
        "total_attended": state["portal"]["present"],
        "total_absent": state["portal"]["absent"],
        "total_classes": state["portal"]["total"],
        "overall_percentage": state["portal"]["percentage"],
    }

    session["attendance_data"] = attendance_data
    session["portal_username"] = username
    save_user_leaves(dict(DEFAULT_SELECTED_LEAVES))
    session["planner_loaded"] = False
    session["planner_choice_made"] = False
    session.pop("sessional_step", None)
    session.pop("planner_target_attendance", None)
    session.pop("planner_event_checked", None)
    session.pop("pending_event", None)
    session.pop("today_scenario_result", None)
    session.pop("until_date_scenario", None)
    session.pop("target_scenario", None)
    session.pop("safe_leaves_scenario", None)

    print("Website received:", len(subjects), "subjects")
    print("Portal attendance:", state["portal"]["present"], "/", state["portal"]["total"])
    print("Portal:", state["portal"]["percentage"], "%")
    print("Site:", state["site"]["percentage"], "%")
    print("Effective:", state["effective"]["percentage"], "%")
    print("Planner data is deferred until the user opens the planner.")

    return render_dashboard(attendance_data)



@app.route("/attendance-by-date")
def attendance_by_date():
    """Return date-specific attendance without changing planner state."""
    attendance_data = get_user_attendance()
    token = get_planner_token(attendance_data)
    if not token:
        return jsonify({"error": "Attendance session is not available."}), 404
    selected_date = request.args.get("date", "").strip()
    if not selected_date:
        return jsonify({"error": "Choose a date."}), 400
    try:
        return jsonify(get_attendance_for_date(token, selected_date))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except PortalUnavailableError as error:
        print("\nAttendance-by-date load failed\n", error)
        return jsonify({"error": str(error)}), 503


@app.route("/today-attendance")
def today_attendance():
    """Return today's journey or the previous teaching day's history."""
    attendance_data = get_user_attendance()
    token = get_planner_token(attendance_data)
    if not token:
        return jsonify({"error": "Attendance session is not available."}), 404
    try:
        if request.args.get("date") == "previous":
            return jsonify(get_previous_teaching_day(token))
        return jsonify(get_today_attendance_details(token))
    except PortalUnavailableError as e:
        print("\nAttendance journey load failed\n", e)
        return jsonify({"error": str(e)}), 503


@app.route("/profile-photo")
def profile_photo():
    """Serve the authenticated NIET profile photo to the dashboard."""
    attendance_data = get_user_attendance()
    token = get_planner_token(attendance_data)

    if not token:
        return ("", 404)

    try:
        body, content_type = get_profile_photo_response(token)
    except PortalUnavailableError:
        return ("", 404)

    response = Response(body, mimetype=content_type.split(";")[0])
    response.headers["Cache-Control"] = "no-store, private"
    response.headers["Vary"] = "Cookie"
    return response


@app.route("/sw.js")
def service_worker():
    """Return an empty JS response for browsers probing for a service worker."""
    return Response("", mimetype="application/javascript")


@app.route("/logout", methods=["POST"])
def logout():
    """End the current BunkMaster login and discard saved portal state."""
    attendance_data = get_user_attendance()
    token = get_planner_token(attendance_data)

    if token:
        clear_portal_session(token)

    session.clear()
    return redirect("/")


@app.route("/load-planner", methods=["POST"])
def load_planner():
    """Load expensive subject-wise data only when planning is requested."""
    attendance_data = get_user_attendance()
    token = get_planner_token(attendance_data)

    if not token:
        return render_dashboard(
            attendance_data,
            portal_error="unavailable",
            page="what_if",
        )

    try:
        today_logged, remaining_today = get_today_attendance(token)
    except PortalUnavailableError as e:
        print("\nDeferred planner load failed\n", e)
        return render_dashboard(
            attendance_data,
            portal_error="unavailable",
        )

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

    return redirect(request.form.get("next", "/what-if"))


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
        return redirect("/what-if?scenario=sessional")

    session["sessional_step"] = 4
    session.modified = True

    # Keep the user inside Scenario 2 after the final checkpoint.
    # Redirecting also makes /what-if?scenario=sessional the single source
    # of truth for rendering the completed planner state.
    return redirect("/what-if?scenario=sessional")


@app.route("/event", methods=["POST"])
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
        return redirect(request.form.get("return_to", "/what-if"))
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
    return redirect(request.form.get("return_to", "/what-if"))


@app.route("/planner-target", methods=["POST"])
def planner_target():
    attendance_data = get_user_attendance()
    if not attendance_data.get("subjects") or not session.get("planner_loaded", False):
        return redirect("/")

    return_to = request.form.get("return_to", "/what-if?scenario=sessional")

    if not save_planner_target(request.form.get("target_attendance")):
        return redirect(return_to)

    return redirect(return_to)


@app.route("/scenario/today", methods=["POST"])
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
    return redirect(request.form.get("return_to", "/what-if?scenario=today"))


@app.route("/what-if")
def what_if_page():
    """Show the What-If scenario selector and the selected scenario flow."""
    attendance_data = get_user_attendance()
    if not attendance_data.get("subjects"):
        return render_dashboard(attendance_data, page="home")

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


@app.route("/scenario/until-date", methods=["POST"])
def until_date_scenario():
    attendance_data = get_user_attendance()
    if not attendance_data.get("subjects") or not session.get("planner_loaded", False):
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
    return redirect("/what-if?scenario=until-date")

@app.route("/scenario/target", methods=["POST"])
def target_scenario():
    attendance_data = get_user_attendance()
    if not attendance_data.get("subjects") or not session.get("planner_loaded", False):
        return redirect("/what-if?scenario=target")
    if not session.get("planner_event_checked", False):
        return redirect("/what-if?scenario=target")
    pending_event = get_pending_event()
    raw_target = request.form.get("target_attendance", 75)
    result = calculate_target_scenario(attendance_data, pending_event, raw_target)
    session["target_scenario"] = result
    session.modified = True
    return redirect("/what-if?scenario=target")

@app.route("/scenario/safe-leaves", methods=["POST"])
def safe_leaves_scenario():
    attendance_data = get_user_attendance()
    if not attendance_data.get("subjects") or not session.get("planner_loaded", False):
        return redirect("/what-if?scenario=safe-leaves")
    if not session.get("planner_event_checked", False):
        return redirect("/what-if?scenario=safe-leaves")
    result = calculate_safe_leaves_scenario(attendance_data, get_pending_event(), request.form.get("target_attendance", 75))
    session["safe_leaves_scenario"] = result
    session.modified = True
    return redirect("/what-if?scenario=safe-leaves")

@app.route("/what-if/today")
def today_scenario_page():
    """Compatibility route for the Today scenario."""
    return redirect("/what-if?scenario=today")


@app.route("/sessional")
def sessional_scenario_page():
    """Compatibility route for the Sessional scenario."""
    return redirect("/what-if?scenario=sessional")


@app.route("/sessional-1", methods=["POST"])
def sessional_1():
    return handle_checkpoint_submission(0)


@app.route("/sessional-2", methods=["POST"])
def sessional_2():
    return handle_checkpoint_submission(1)


@app.route("/sessional-3", methods=["POST"])
def sessional_3():
    return handle_checkpoint_submission(2)


@app.route("/reset")
def reset_session():
    session.clear()
    return render_dashboard(empty_attendance(), page="home")


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
    )