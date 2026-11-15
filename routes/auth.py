import math
from flask import Blueprint, Response, jsonify, redirect, request, send_from_directory, session

from attendance_state import build_attendance_state
from crypto_utils import encrypt_credential
from helpers import (
    DEFAULT_SELECTED_LEAVES,
    empty_attendance,
    ensure_active_portal_token,
    get_planner_token,
    get_user_attendance,
    render_dashboard,
    save_user_leaves,
)
from portal import (
    PortalLoginError,
    PortalUnavailableError,
    clear_portal_session,
    get_attendance,
    get_profile_photo_response,
    is_portal_session_active,
    refresh_portal_attendance,
)

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", endpoint="login")
def login_page():
    """Show the login view preserving the destination page."""
    next_page = request.args.get("next", "").strip() or "home"
    reason = request.args.get("reason", "").strip().lower()
    ig_id = request.args.get("ig_id", "").strip()
    if ig_id:
        session["pending_ig_id"] = ig_id
        session.modified = True
    portal_error = "expired" if reason in ("expired", "timeout") else None
    return render_dashboard(empty_attendance(), portal_error=portal_error, page=next_page)


@auth_bp.route("/api/quick-relogin", methods=["POST"], endpoint="quick_relogin")
@auth_bp.route("/quick-relogin", methods=["POST"])
def quick_relogin():
    """Quick AJAX re-authentication when session expires without full page reload."""
    data = request.get_json(silent=True) or request.form or {}
    username = (data.get("username") or session.get("portal_username") or "").strip()
    password = (data.get("password") or "").strip()
    remember_me = data.get("remember_me") in ("true", "on", "1", True)

    if not username or not password:
        return jsonify({"success": False, "error": "Username and password are required."}), 400

    try:
        subjects = get_attendance(username, password)
    except PortalLoginError:
        return jsonify({"success": False, "error": "Incorrect college password. Please try again."}), 401
    except PortalUnavailableError as e:
        return jsonify({"success": False, "error": str(e) or "College portal is currently unreachable."}), 503
    except Exception as e:
        return jsonify({"success": False, "error": f"Portal login failed: {e}"}), 500

    if not subjects:
        return jsonify({"success": False, "error": "No attendance data returned from portal."}), 503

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
    if remember_me:
        session["portal_auth_enc"] = encrypt_credential(password)
        session.permanent = True
    else:
        session.pop("portal_auth_enc", None)
        session.permanent = False
    session.modified = True

    # Compute margin / recovery pill details
    eff_present = state["effective"]["present"]
    eff_total = state["effective"]["total"]
    eff_pct = state["effective"]["percentage"]
    if eff_total > 0:
        if eff_pct >= 75:
            eff_margin = int((eff_present - 0.75 * eff_total) / 0.75)
            margin_text = f"{eff_margin} can skip"
            margin_type = "safe"
        else:
            eff_needed = int(math.ceil((0.75 * eff_total - eff_present) / 0.25))
            margin_text = f"Need +{eff_needed}"
            margin_type = "danger"
    else:
        margin_text = "0 can skip"
        margin_type = "safe"

    return jsonify({
        "success": True,
        "message": "Re-authenticated successfully.",
        "portal_present": state["portal"]["present"],
        "portal_absent": state["portal"]["absent"],
        "portal_total": state["portal"]["total"],
        "portal_percentage": state["portal"]["percentage"],
        "site_present": state["site"]["present"],
        "site_total": state["site"]["total"],
        "site_percentage": state["site"]["percentage"],
        "effective_present": state["effective"]["present"],
        "effective_total": state["effective"]["total"],
        "effective_percentage": state["effective"]["percentage"],
        "unmarked": state.get("unmarked", 0),
        "is_safe": eff_pct >= 75,
        "margin_text": margin_text,
        "margin_type": margin_type,
    })


@auth_bp.route("/get-attendance", methods=["POST"], endpoint="get_attendance_page")
def get_attendance_page():
    username = request.form.get("username")
    password = request.form.get("password")
    next_page = request.form.get("next", "").strip() or "home"
    remember_me = request.form.get("remember_me") in ("true", "on", "1", True)

    print("\n[LOGIN] POST /get-attendance received", flush=True)
    print(f"[LOGIN] Username: {username or '<missing>'}", flush=True)
    print(f"[LOGIN] Password supplied: {bool(password)}", flush=True)
    print(f"[LOGIN] Target destination: {next_page}", flush=True)
    print("[LOGIN] Starting attendance retrieval...", flush=True)

    if not username or not password:
        print("[LOGIN] Missing username or password; refusing portal request.", flush=True)
        return render_dashboard(empty_attendance(), portal_error="login", page=next_page)

    try:
        subjects = get_attendance(username, password)
    except PortalUnavailableError as e:
        print("\nNIET PORTAL UNAVAILABLE\n", e, flush=True)
        return render_dashboard(empty_attendance(), portal_error="unavailable", page=next_page)
    except PortalLoginError as e:
        print("\nNIET LOGIN FAILED\n", e, flush=True)
        return render_dashboard(empty_attendance(), portal_error="login", page=next_page)
    except Exception as e:
        print("\nUnexpected portal error:\n", e, flush=True)
        return render_dashboard(empty_attendance(), portal_error="unavailable", page=next_page)

    if not subjects:
        print("No attendance data was returned.", flush=True)
        return render_dashboard(empty_attendance(), portal_error="unavailable", page=next_page)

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
    if remember_me:
        session["portal_auth_enc"] = encrypt_credential(password)
        session.permanent = True
    else:
        session.pop("portal_auth_enc", None)
        session.permanent = False

    # Auto-link Instagram account if student came from Instagram bot login link
    pending_ig_id = session.pop("pending_ig_id", None)
    was_bot_login = False
    if pending_ig_id:
        was_bot_login = True
        try:
            from bot.context import link_student
            from bot.meta_client import send_button_template
            details_token = subjects[0].get("_bunkmaster_subject_details_token", "") if subjects and isinstance(subjects[0], dict) else ""
            last_att = {
                "portal_percentage": state["portal"]["percentage"],
                "portal_present": state["portal"]["present"],
                "portal_total": state["portal"]["total"],
                "freeze_classes": state.get("unmarked", 0),
                "effective_percentage": state["effective"]["percentage"],
                "effective_present": state["effective"]["present"],
                "effective_total": state["effective"]["total"],
            }
            link_student(
                user_id=pending_ig_id,
                username=username,
                portal_auth_enc=session.get("portal_auth_enc", "") if remember_me else "",
                remember_me=bool(remember_me),
                name=username,
                last_attendance=last_att,
                details_token=details_token,
            )
            send_button_template(
                to=pending_ig_id,
                text=(
                    f"🎉 *Account Connected!*\n\n"
                    f"Welcome, *{username}*! Your NIET college portal is now linked.\n\n"
                    f"Tap below to check your attendance:"
                ),
                buttons=[
                    {"type": "postback", "title": "📊 Get Attendance", "id": "att"},
                    {"type": "web_url", "title": "🌐 Open Website", "url": "https://tein.onrender.com"},
                ]
            )
        except Exception as link_err:
            print(f"[AUTH BOT LINK ERROR] {link_err}", flush=True)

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

    print("Website received:", len(subjects), "subjects", flush=True)
    print(f"Portal attendance: {state['portal']['present']} / {state['portal']['total']}", flush=True)
    print(f"Portal: {state['portal']['percentage']}%", flush=True)
    print(f"Site: {state['site']['percentage']}%", flush=True)
    print(f"Effective: {state['effective']['percentage']}%", flush=True)
    print("Planner data is deferred until the user opens the planner.", flush=True)

    if was_bot_login:
        return """<!DOCTYPE html>
<html>
<head>
    <title>TEIN · Connected</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: system-ui, -apple-system, sans-serif; background: #0f172a; color: #f8fafc; padding: 40px 20px; text-align: center; }
        .card { max-width: 420px; margin: 40px auto; background: #1e293b; border: 1px solid #334155; border-radius: 20px; padding: 32px 24px; box-shadow: 0 10px 25px rgba(0,0,0,0.3); }
        .icon { font-size: 48px; margin-bottom: 16px; }
        h2 { margin: 0 0 10px; font-size: 22px; color: #38bdf8; }
        p { color: #94a3b8; font-size: 15px; line-height: 1.5; margin: 0 0 24px; }
        .btn { display: block; width: 100%; box-sizing: border-box; background: #2563eb; color: #fff; padding: 12px 0; border-radius: 12px; font-weight: 600; text-decoration: none; font-size: 15px; border: none; cursor: pointer; }
        .btn-sub { display: inline-block; margin-top: 14px; color: #94a3b8; font-size: 13px; text-decoration: underline; }
    </style>
</head>
<body>
    <div class="card">
        <div class="icon">✅</div>
        <h2>Connected Successfully!</h2>
        <p>Your college portal is linked to <strong>@teinbot</strong>.<br>You can now close this window and return to Instagram chat.</p>
        <button class="btn" onclick="window.close();">Done (Close Window)</button>
        <a href="/" class="btn-sub">Or continue to Web Dashboard &rarr;</a>
    </div>
    <script>
        setTimeout(function() {
            try { window.close(); } catch(e) {}
        }, 1800);
    </script>
</body>
</html>"""

    if next_page in ("what_if", "what-if", "/what-if"):
        return redirect("/what-if")
    elif next_page in ("subjects", "/subjects"):
        return redirect("/subjects")
    elif next_page.startswith("/") and not next_page.startswith("//"):
        return redirect(next_page)

    return redirect("/")


@auth_bp.route("/sync-attendance", methods=["POST"], endpoint="sync_attendance")
def sync_attendance():
    """Live re-sync of student attendance directly from NIET ERP in ~150ms without re-login."""
    attendance_data = get_user_attendance()
    token = ensure_active_portal_token(attendance_data)
    if not token:
        return jsonify({"success": False, "error": "expired", "message": "Session expired. Please sign in again."}), 401

    try:
        new_subjects = refresh_portal_attendance(token)
    except PortalLoginError:
        # Invalidate dead portal session from memory
        clear_portal_session(token)
        # If student enabled Remember Me, attempt silent background re-auth
        token = ensure_active_portal_token(None)
        if not token:
            return jsonify({"success": False, "error": "expired", "message": "College portal session expired. Please sign in again."}), 401
        try:
            new_subjects = refresh_portal_attendance(token)
        except Exception as e:
            return jsonify({"success": False, "error": "failed", "message": f"Sync failed: {e}"}), 500
    except PortalUnavailableError as e:
        return jsonify({"success": False, "error": "unavailable", "message": str(e)}), 503
    except Exception as e:
        return jsonify({"success": False, "error": "failed", "message": f"Sync failed: {e}"}), 500

    # Ensure details token remains intact on first record
    if new_subjects and isinstance(new_subjects, list):
        new_subjects[0]["_bunkmaster_subject_details_token"] = token

    # Reset planner_loaded and invalidate journey cache so fresh live timetable is checked next time
    session["planner_loaded"] = False
    from portal.cache import _TODAY_ATTENDANCE_CACHE
    for k in list(_TODAY_ATTENDANCE_CACHE):
        if isinstance(k, tuple) and k and k[0] == token:
            _TODAY_ATTENDANCE_CACHE.pop(k, None)

    # Build fresh attendance state using standard calculation rules
    state = build_attendance_state({"subjects": new_subjects})

    # Update session attendance data
    attendance_data = {
        "subjects": new_subjects,
        "total_attended": state["portal"]["present"],
        "total_absent": state["portal"]["absent"],
        "total_classes": state["portal"]["total"],
        "overall_percentage": state["portal"]["percentage"],
    }
    session["attendance_data"] = attendance_data
    session.pop("today_scenario_result", None)
    session.pop("until_date_scenario", None)
    session.pop("target_scenario", None)
    session.pop("safe_leaves_scenario", None)
    session.modified = True

    # Compute margin / recovery pill details
    eff_present = state["effective"]["present"]
    eff_total = state["effective"]["total"]
    eff_pct = state["effective"]["percentage"]
    if eff_total > 0:
        if eff_pct >= 75:
            eff_margin = int((eff_present - 0.75 * eff_total) / 0.75)
            margin_text = f"{eff_margin} can skip"
            margin_type = "safe"
        else:
            eff_needed = int(math.ceil((0.75 * eff_total - eff_present) / 0.25))
            margin_text = f"Need +{eff_needed}"
            margin_type = "danger"
    else:
        margin_text = "0 can skip"
        margin_type = "safe"

    return jsonify({
        "success": True,
        "portal_present": state["portal"]["present"],
        "portal_absent": state["portal"]["absent"],
        "portal_total": state["portal"]["total"],
        "portal_percentage": state["portal"]["percentage"],
        "site_present": state["site"]["present"],
        "site_total": state["site"]["total"],
        "site_percentage": state["site"]["percentage"],
        "effective_present": state["effective"]["present"],
        "effective_total": state["effective"]["total"],
        "effective_percentage": state["effective"]["percentage"],
        "unmarked": state.get("unmarked", 0),
        "is_safe": eff_pct >= 75,
        "margin_text": margin_text,
        "margin_type": margin_type,
    })


DEFAULT_AVATAR_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
<circle cx="50" cy="50" r="50" fill="#f8fafc"/>
<circle cx="50" cy="38" r="18" fill="#94a3b8"/>
<path d="M50 62 c-18 0 -32 10 -32 24 a50 50 0 0 0 64 0 c0 -14 -14 -24 -32 -24 z" fill="#94a3b8"/>
</svg>"""


@auth_bp.route("/profile-photo", endpoint="profile_photo")
def profile_photo():
    """Serve the authenticated NIET profile photo to the dashboard, or fallback cleanly to default avatar without blocking."""
    attendance_data = get_user_attendance()
    token = get_planner_token(attendance_data)

    if not token or not is_portal_session_active(token):
        resp = Response(DEFAULT_AVATAR_SVG, mimetype="image/svg+xml")
        resp.headers["Cache-Control"] = "private, max-age=1800"
        resp.headers["X-Avatar-Type"] = "default"
        return resp

    try:
        body, content_type = get_profile_photo_response(token)
    except Exception:
        resp = Response(DEFAULT_AVATAR_SVG, mimetype="image/svg+xml")
        resp.headers["Cache-Control"] = "private, max-age=1800"
        resp.headers["X-Avatar-Type"] = "default"
        return resp

    response = Response(body, mimetype=content_type.split(";")[0])
    response.headers["Cache-Control"] = "private, max-age=86400"
    response.headers["Vary"] = "Cookie"
    response.headers["X-Avatar-Type"] = "photo"
    return response


@auth_bp.route("/sw.js", endpoint="service_worker")
def service_worker():
    """Serve the PWA service worker with root scope permissions."""
    response = send_from_directory("static", "sw.js", mimetype="application/javascript")
    response.headers["Service-Worker-Allowed"] = "/"
    response.headers["Cache-Control"] = "no-cache"
    return response


@auth_bp.route("/manifest.json", endpoint="pwa_manifest")
def pwa_manifest():
    """Serve the Web App Manifest for mobile PWA installation."""
    response = send_from_directory("static", "manifest.json", mimetype="application/manifest+json")
    response.headers["Cache-Control"] = "max-age=86400"
    return response


@auth_bp.route("/favicon.ico", endpoint="favicon")
def favicon():
    """Serve standard favicon for browser tabs."""
    response = send_from_directory("static", "favicon.ico", mimetype="image/x-icon")
    response.headers["Cache-Control"] = "max-age=86400"
    return response


@auth_bp.route("/logout", methods=["GET", "POST"], endpoint="logout")
def logout():
    """End the current BunkMaster login and discard saved portal state."""
    attendance_data = get_user_attendance()
    token = get_planner_token(attendance_data)

    if token:
        clear_portal_session(token)

    session.clear()
    return redirect("/")


@auth_bp.route("/reset", endpoint="reset_session")
def reset_session():
    session.clear()
    return render_dashboard(empty_attendance(), page="home")


@auth_bp.route("/auth/callback", methods=["GET", "POST"], endpoint="auth_callback")
def auth_callback():
    """
    OAuth Redirect Callback endpoint.
    Handles redirects from Meta / Instagram Login for Business.
    """
    error = request.args.get("error")
    error_reason = request.args.get("error_reason")
    error_description = request.args.get("error_description")

    if error or error_description:
        err_msg = error_description or error_reason or error or "Unknown authentication error."
        return f"""<!DOCTYPE html>
<html>
<head><title>TEIN · Authentication Error</title><meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body style="font-family:system-ui,-apple-system,sans-serif;background:#fff8f6;color:#991b1b;padding:30px;text-align:center;">
    <h2>Authentication Failed</h2>
    <p>{err_msg}</p>
    <p><a href="/" style="color:#f97316;font-weight:600;">Return to TEIN</a></p>
</body>
</html>""", 400

    return """<!DOCTYPE html>
<html>
<head>
    <title>TEIN · Authentication Connected</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: system-ui, -apple-system, sans-serif; background: #fffcf8; color: #1c1917; padding: 40px 20px; text-align: center; }
        .card { max-width: 440px; margin: 0 auto; background: #ffffff; border: 1.5px solid #fed7aa; border-radius: 16px; padding: 30px 24px; box-shadow: 0 4px 16px rgba(0,0,0,0.04); }
        h2 { color: #ea580c; margin-top: 0; }
        p { color: #78716c; font-size: 14.5px; line-height: 1.5; }
        a.btn { display: inline-block; margin-top: 14px; background: linear-gradient(135deg, #f97316, #ea580c); color: #fff; text-decoration: none; padding: 10px 22px; border-radius: 9999px; font-weight: 700; font-size: 14px; }
    </style>
</head>
<body>
    <div class="card">
        <h2>Authentication Successful</h2>
        <p>Your Meta / Instagram account is connected to <strong>TEIN</strong>.</p>
        <p>You can close this tab and return to the application.</p>
        <a href="/" class="btn">Go to Dashboard</a>
    </div>
</body>
</html>""", 200
