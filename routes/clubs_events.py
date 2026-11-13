from flask import Blueprint, render_template, request, send_file

from clubs import get_club, get_clubs
from event_media import extract_event_image
from event_submissions import create_event_submission
from events import get_events, get_events_for_club

clubs_events_bp = Blueprint("clubs_events", __name__)


@clubs_events_bp.route("/media/event/<club_slug>/<event_index>")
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
        path = extract_event_image(
            source_url,
            page_number,
            f"extractor-v2-{club_slug}-{index}-{source_url}-{page_number}",
        )
    except Exception as exc:
        print("Event media extraction failed:", exc)
        return ("", 404)

    return send_file(path, mimetype="image/jpeg", max_age=86400)


@clubs_events_bp.route("/events")
def events_page():
    """Show the TEIN-wide event feed."""
    return render_template("events.html", events=get_events(), page="events")


@clubs_events_bp.route("/events/submit", methods=["GET", "POST"])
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


@clubs_events_bp.route("/clubs")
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


@clubs_events_bp.route("/clubs/<slug>")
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
    return render_template(
        "club_detail.html",
        club=club,
        events=get_events_for_club(slug),
        page="clubs",
    )
