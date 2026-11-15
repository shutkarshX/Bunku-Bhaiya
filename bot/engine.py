"""
bot/engine.py — Clean, Single-Purpose Natural Language Intent Parser for TEIN.

Strictly handles student authentication and live attendance checks (Portal %, Freeze Classes, Effective Attendance).
"""

import logging
from typing import Dict, Any, Optional

from bot.context import (
    get_linked_student,
    link_student,
    unlink_student,
    update_student_attendance,
    update_student_token,
)
from bot.formatter import (
    format_home_attendance,
)
from bot.meta_client import (
    send_text_message,
    send_button_template,
    get_user_profile,
    mark_as_read,
)
from attendance_state import build_attendance_state
from crypto_utils import decrypt_credential
import portal

logger = logging.getLogger("tein.bot.engine")


def handle_incoming_message(sender_id: str, text: str, message_id: Optional[str] = None):
    """
    Main entry point for incoming Instagram messages.
    sender_id: Instagram Scoped User ID (IGSID).
    text: Message text or interactive button payload.
    """
    if message_id:
        mark_as_read(message_id)

    raw_text = (text or "").strip()
    clean_text = raw_text.lower()
    logger.info("Bot processing message from %s: '%s'", sender_id, raw_text)

    # 1. Check if user is linked to an NIET student account
    student = get_linked_student(sender_id)

    # 2. Unlinked User Flow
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
                f"{greeting} Welcome to *TEIN*.\n\n"
                "To view your live college attendance safely, please link your NIET portal below:\n\n"
                "🔐 _Your password is never shared in chat and stays completely private._"
            ),
            buttons=[{
                "type": "web_url",
                "url": f"https://tein.onrender.com/login?ig_id={sender_id}",
                "title": "🔐 Connect TEIN",
            }]
        )
        return

    # 3. Linked User Flow

    # A. Unlink / Logout
    if clean_text in ("logout", "unlink", "exit"):
        unlink_student(sender_id)
        send_text_message(
            sender_id,
            "✅ *Successfully unlinked!*\nYour account has been unlinked from TEIN Bot."
        )
        return

    # B. Attendance Request
    if clean_text in ("att", "attendance", "percent", "percentage", "stats", "btn_att", "get attendance"):
        _handle_attendance_request(sender_id, student)
        return

    # C. Default: Friendly greeting + 1 quick button to get attendance
    student_name = student.get("name", "")
    send_button_template(
        to=sender_id,
        text=f"Welcome back, *{student_name}*!\n\nTap below to check your attendance:",
        buttons=[
            {"type": "postback", "title": "📊 Get Attendance", "id": "att"},
        ]
    )


def _process_login_command(sender_id: str, raw_text: str):
    """Developer fallback for manual testing in CLI or DM."""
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
        result = portal.get_attendance(username, password)
        if result and isinstance(result, list):
            state = build_attendance_state({"subjects": result})
            snapshot = {
                "portal_percentage": state["portal"]["percentage"],
                "portal_present": state["portal"]["present"],
                "portal_total": state["portal"]["total"],
                "freeze_classes": state.get("unmarked", 0),
                "effective_percentage": state["effective"]["percentage"],
                "effective_present": state["effective"]["present"],
                "effective_total": state["effective"]["total"],
            }
            details_token = result[0].get("_bunkmaster_subject_details_token", "") if isinstance(result[0], dict) else ""
            link_student(sender_id, username, password=password, name=username, last_attendance=snapshot, details_token=details_token)
            send_button_template(
                to=sender_id,
                text=f"🎉 *Login Successful!*\nLinked student account *{username}*.\n\nTap below to check your attendance:",
                buttons=[
                    {"type": "postback", "title": "📊 Get Attendance", "id": "att"},
                ]
            )
        else:
            send_text_message(sender_id, "❌ *Login Failed:*\nIncorrect username or password. Please verify and try again.")
    except Exception as e:
        logger.error("Error during bot portal login: %s", e)
        send_text_message(sender_id, "⚠️ Could not connect to NIET portal right now. Please try again later.")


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
                send_text_message(sender_id, msg)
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
                send_text_message(sender_id, msg)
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
            ]
        )
        return

    # 4. Fallback if no snapshot available
    send_button_template(
        to=sender_id,
        text="⚠️ Your session has expired.\n\nPlease connect your NIET portal to view live attendance:",
        buttons=[{
            "type": "web_url",
            "title": "🔐 Connect TEIN",
            "url": f"https://tein.onrender.com/login?ig_id={sender_id}",
        }]
    )
