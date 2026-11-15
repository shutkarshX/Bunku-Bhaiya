"""
bot/engine.py — Natural Language Intent Parser & Central Dispatch Engine.

Processes incoming WhatsApp / Messenger student messages, verifies authentication,
invokes backend portal / scenario calculations, and dispatches responses.
"""

import re
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from bot.context import (
    get_linked_student,
    link_student,
    unlink_student,
    update_student_attendance,
    update_student_token,
    get_user_state,
    set_user_state,
    clear_user_state,
)
from bot.formatter import (
    format_welcome,
    format_home_attendance,
    format_attendance_summary,
    format_today_schedule,
    format_safe_leaves,
    format_target_calculation,
    format_help,
)
from bot.meta_client import (
    send_text_message,
    send_button_template,
    send_interactive_buttons,
    get_user_profile,
    mark_as_read,
)
from attendance_state import build_attendance_state
from crypto_utils import decrypt_credential
import portal
import scenario_engine

logger = logging.getLogger("tein.bot.engine")


def handle_incoming_message(sender_id: str, text: str, message_id: Optional[str] = None):
    """
    Main entry point for incoming WhatsApp / Messenger messages.
    sender_id: Phone number (e.g. '919876543210') or user PSID.
    text: Message text or interactive button payload.
    """
    if message_id:
        mark_as_read(message_id)

    raw_text = text.strip()
    clean_text = raw_text.lower()

    # 1. Check if user is in an active multi-turn state (e.g. Awaiting Login Credentials)
    state_info = get_user_state(sender_id)
    if state_info:
        handled = _handle_conversational_state(sender_id, raw_text, state_info)
        if handled:
            return

    # 2. Check if student is linked
    student = get_linked_student(sender_id)

    # 3. If not linked, check if user is trying to log in or greeting
    if not student:
        # Developer fallback: allow inline LOGIN command if sent explicitly
        if clean_text.startswith("login "):
            _process_login_command(sender_id, raw_text)
            return

        profile = get_user_profile(sender_id)
        first_name = profile.get("first_name") or profile.get("name") or ""
        greeting = f"Hey {first_name}! 👋" if first_name else "Hey there! 👋"
        send_button_template(
            to=sender_id,
            text=(
                f"{greeting} Welcome to *TEIN Assistant*.\n\n"
                "To view your live college attendance safely, please link your NIET portal below:\n\n"
                "🔐 _Your password is never shared in chat and stays completely private._"
            ),
            buttons=[{
                "type": "web_url",
                "url": f"https://tein.onrender.com/login?ig_id={sender_id}",
                "title": "🔐 Connect Portal",
            }]
        )
        return

    # 4. User is linked! Route intents:

    # A. Greetings / Menu
    if clean_text in ("hi", "hello", "hey", "start", "menu", "help"):
        send_button_template(
            to=sender_id,
            text=f"Welcome back, *{student.get('name', '')}*!\n\nTap below to check your attendance:",
            buttons=[
                {"type": "postback", "title": "📊 Get Attendance", "id": "att"},
                {"type": "web_url", "title": "🌐 Open Website", "url": "https://tein.onrender.com"}
            ]
        )
        return

    # B. Attendance Summary
    if clean_text in ("att", "attendance", "percent", "percentage", "stats", "btn_att"):
        _handle_attendance_request(sender_id, student)
        return

    # C. Today's Classes & Timetable
    if clean_text in ("today", "schedule", "timetable", "classes", "btn_today"):
        _handle_today_request(sender_id, student)
        return

    # D. Safe Leaves / Bunk Allowance
    if clean_text in ("bunk", "safe", "leaves", "safe leaves", "margin", "btn_safe"):
        _handle_safe_leaves_request(sender_id, student)
        return

    # E. Target % Calculation (e.g. "target 75" or "target 80%")
    target_match = re.search(r"target\s*(\d{1,2}(?:\.\d+)?)", clean_text)
    if target_match:
        target_pct = float(target_match.group(1))
        _handle_target_request(sender_id, student, target_pct)
        return

    # F. Logout / Unlink
    if clean_text in ("logout", "unlink", "exit"):
        unlink_student(sender_id)
        send_text_message(
            sender_id,
            "✅ *Successfully unlinked!*\nYour credentials have been removed from TEIN WhatsApp Bot."
        )
        return

    # Default fallback
    send_text_message(
        sender_id,
        "❓ I didn't recognize that command.\n\n" + format_help()
    )


def _process_login_command(sender_id: str, raw_text: str):
    parts = raw_text.split()
    if len(parts) < 3:
        send_text_message(
            sender_id,
            "⚠️ Invalid format.\nPlease send:\n*LOGIN <username> <password>*\n\n_Example: LOGIN 2101330100123 Pass123_"
        )
        return

    username = parts[1].strip()
    password = parts[2].strip()

    send_text_message(sender_id, "⏳ Verifying your credentials with NIET ERP...")

    try:
        # Verify credentials live against portal
        result = portal.get_attendance(username, password)
        if result and result.get("subjects"):
            student_name = username
            link_student(sender_id, username, password, name=student_name)
            buttons = [
                {"id": "btn_att", "title": "📊 Attendance"},
                {"id": "btn_today", "title": "📅 Today"},
                {"id": "btn_safe", "title": "🛡️ Safe Leaves"},
            ]
            send_interactive_buttons(
                sender_id,
                f"🎉 *Login Successful!*\nLinked student account *{username}*.\n\nWhat would you like to check first?",
                buttons,
            )
        else:
            error_msg = result.get("error", "Incorrect username or password.") if result else "Login failed."
            send_text_message(sender_id, f"❌ *Login Failed:*\n{error_msg}\nPlease verify your details and try again.")
    except Exception as e:
        logger.error("Error during bot portal login: %s", e)
        send_text_message(sender_id, "⚠️ Could not connect to NIET portal right now. Please try again in a few moments.")


def _resolve_password(student: Dict[str, Any]) -> str:
    """Safely retrieves or decrypts student portal password if available."""
    if student.get("password"):
        return student["password"]
    enc = student.get("portal_auth_enc")
    if enc:
        try:
            return decrypt_credential(enc)
        except Exception as e:
            logger.error("Failed to decrypt credentials: %s", e)
    return ""


def _handle_attendance_request(sender_id: str, student: Dict[str, Any]):
    details_token = student.get("details_token", "")
    remember_me = student.get("remember_me", False)

    # 1. Fast path: check if live session is active in memory (~150ms refresh)
    if details_token and portal.is_portal_session_active(details_token):
        try:
            subjects = portal.refresh_portal_attendance(details_token)
            if subjects:
                state = build_attendance_state({"subjects": subjects})
                snapshot = {
                    "portal_percentage": state["portal"]["percentage"],
                    "portal_present": state["portal"]["present"],
                    "portal_total": state["portal"]["total"],
                    "freeze_classes": state.get("unmarked", 0),
                    "effective_percentage": state["effective"]["percentage"],
                    "effective_present": state["effective"]["present"],
                    "effective_total": state["effective"]["total"],
                }
                update_student_attendance(sender_id, snapshot)
                msg = format_home_attendance(snapshot, is_expired=False)
                send_button_template(
                    to=sender_id,
                    text=msg,
                    buttons=[
                        {"type": "web_url", "title": "🌐 Open Website", "url": "https://tein.onrender.com"}
                    ]
                )
                return
        except Exception as e:
            logger.info("Fast refresh inactive or failed for %s: %s", sender_id, e)

    # 2. Session expired, but Remember Me is ON (Silent background auto-relogin)
    password = _resolve_password(student)
    if remember_me and password:
        send_text_message(sender_id, "⏳ Fetching live attendance from portal...")
        try:
            subjects = portal.get_attendance(student["username"], password)
            if subjects:
                new_token = subjects[0].get("_bunkmaster_subject_details_token", "") if isinstance(subjects[0], dict) else ""
                if new_token:
                    update_student_token(sender_id, new_token)
                state = build_attendance_state({"subjects": subjects})
                snapshot = {
                    "portal_percentage": state["portal"]["percentage"],
                    "portal_present": state["portal"]["present"],
                    "portal_total": state["portal"]["total"],
                    "freeze_classes": state.get("unmarked", 0),
                    "effective_percentage": state["effective"]["percentage"],
                    "effective_present": state["effective"]["present"],
                    "effective_total": state["effective"]["total"],
                }
                update_student_attendance(sender_id, snapshot)
                msg = format_home_attendance(snapshot, is_expired=False)
                send_button_template(
                    to=sender_id,
                    text=msg,
                    buttons=[
                        {"type": "web_url", "title": "🌐 Open Website", "url": "https://tein.onrender.com"}
                    ]
                )
                return
        except Exception as e:
            logger.error("Auto re-login failed for %s: %s", sender_id, e)

    # 3. Session expired and Remember Me is OFF (Return last snapshot + Reconnect button)
    last_att = student.get("last_attendance")
    if last_att and last_att.get("portal_total", 0) > 0:
        msg = format_home_attendance(last_att, is_expired=True)
        send_button_template(
            to=sender_id,
            text=msg,
            buttons=[
                {
                    "type": "web_url",
                    "title": "🔄 Re-connect TEIN",
                    "url": f"https://tein.onrender.com/login?ig_id={sender_id}",
                },
                {"type": "web_url", "title": "🌐 Open Website", "url": "https://tein.onrender.com"},
            ]
        )
        return

    # 4. Fallback if no snapshot available
    send_button_template(
        to=sender_id,
        text="⚠️ Your session has expired.\n\nPlease connect your NIET portal to view live attendance:",
        buttons=[{
            "type": "web_url",
            "title": "🔐 Connect Portal",
            "url": f"https://tein.onrender.com/login?ig_id={sender_id}",
        }]
    )


def _handle_today_request(sender_id: str, student: Dict[str, Any]):
    password = _resolve_password(student)
    if not password:
        send_button_template(
            to=sender_id,
            text="⚠️ Your session has expired.\n\nPlease re-connect to view today's schedule:",
            buttons=[{
                "type": "web_url",
                "title": "🔐 Connect Portal",
                "url": f"https://tein.onrender.com/login?ig_id={sender_id}",
            }]
        )
        return

    send_text_message(sender_id, "⏳ Loading today's schedule...")
    try:
        from portal.schedule import load_today_schedule
        details_token = student.get("details_token", "")
        journey = load_today_schedule(details_token) if details_token else []
        msg = format_today_schedule(journey)
        send_text_message(sender_id, msg)
    except Exception as e:
        logger.error("Error fetching timetable for bot: %s", e)
        send_text_message(sender_id, "⚠️ Error retrieving today's schedule.")


def _handle_safe_leaves_request(sender_id: str, student: Dict[str, Any]):
    password = _resolve_password(student)
    if not password:
        send_button_template(
            to=sender_id,
            text="⚠️ Your session has expired.\n\nPlease re-connect to calculate safe bunks:",
            buttons=[{
                "type": "web_url",
                "title": "🔐 Connect Portal",
                "url": f"https://tein.onrender.com/login?ig_id={sender_id}",
            }]
        )
        return

    try:
        att = portal.get_attendance(student["username"], password)
        if not att:
            send_text_message(sender_id, "⚠️ Attendance data unavailable.")
            return

        scenario = scenario_engine.calculate_safe_leaves(att, target_attendance=75.0)
        msg = format_safe_leaves(scenario)
        send_text_message(sender_id, msg)
    except Exception as e:
        logger.error("Error calculating safe leaves for bot: %s", e)
        send_text_message(sender_id, "⚠️ Error calculating safe leaves.")


def _handle_target_request(sender_id: str, student: Dict[str, Any], target_pct: float):
    password = _resolve_password(student)
    if not password:
        send_button_template(
            to=sender_id,
            text="⚠️ Your session has expired.\n\nPlease re-connect to calculate target attendance:",
            buttons=[{
                "type": "web_url",
                "title": "🔐 Connect Portal",
                "url": f"https://tein.onrender.com/login?ig_id={sender_id}",
            }]
        )
        return

    try:
        att = portal.get_attendance(student["username"], password)
        if not att:
            send_text_message(sender_id, "⚠️ Attendance data unavailable.")
            return

        scenario = scenario_engine.calculate_target_attendance(att, target_attendance=target_pct)
        msg = format_target_calculation(scenario)
        send_text_message(sender_id, msg)
    except Exception as e:
        logger.error("Error calculating target for bot: %s", e)
        send_text_message(sender_id, "⚠️ Error calculating target attendance.")
        send_text_message(sender_id, "⚠️ Error calculating target attendance.")


def _handle_conversational_state(sender_id: str, raw_text: str, state_info: Dict[str, Any]) -> bool:
    # Reserved for interactive multi-step prompts if needed
    return False
