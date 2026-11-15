"""
bot/engine.py — Natural Language Intent Parser & Central Dispatch Engine.

Processes incoming WhatsApp / Messenger student messages, verifies authentication,
invokes backend portal / scenario calculations, and dispatches responses.
"""

import re
import logging
from typing import Dict, Any, Optional

from bot.context import (
    get_linked_student,
    link_student,
    unlink_student,
    get_user_state,
    set_user_state,
    clear_user_state,
)
from bot.formatter import (
    format_welcome,
    format_attendance_summary,
    format_today_schedule,
    format_safe_leaves,
    format_target_calculation,
    format_help,
)
from bot.meta_client import (
    send_text_message,
    send_interactive_buttons,
    mark_as_read,
)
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
        if clean_text in ("hi", "hello", "hey", "start", "menu"):
            send_text_message(
                sender_id,
                "👋 *Welcome to TEIN Assistant!*\n\n"
                "To get started, please link your NIET student account.\n\n"
                "Send your credentials in this format:\n"
                "*LOGIN <username> <password>*\n\n"
                "_Example: LOGIN 2101330100123 MyPassword123_"
            )
            return

        if clean_text.startswith("login"):
            _process_login_command(sender_id, raw_text)
            return

        send_text_message(
            sender_id,
            "🔒 *Account Not Linked*\n\n"
            "Please link your NIET ERP account to check attendance:\n"
            "*LOGIN <username> <password>*\n\n"
            "_Example: LOGIN 2101330100123 MySecretPass_"
        )
        return

    # 4. User is linked! Route intents:

    # A. Greetings / Menu
    if clean_text in ("hi", "hello", "hey", "start", "menu", "help"):
        buttons = [
            {"id": "btn_att", "title": "📊 Attendance"},
            {"id": "btn_today", "title": "📅 Today"},
            {"id": "btn_safe", "title": "🛡️ Safe Leaves"},
        ]
        send_interactive_buttons(sender_id, format_welcome(student.get("name", "")), buttons)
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


def _handle_attendance_request(sender_id: str, student: Dict[str, Any]):
    send_text_message(sender_id, "⏳ Fetching your live attendance...")
    try:
        result = portal.get_attendance(student["username"], student["password"])
        if result and "overall_percentage" in result:
            msg = format_attendance_summary(result)
            send_text_message(sender_id, msg)
        else:
            send_text_message(sender_id, "⚠️ Could not fetch attendance records. Please try again later.")
    except Exception as e:
        logger.error("Error fetching attendance for bot: %s", e)
        send_text_message(sender_id, "⚠️ Error communicating with NIET portal.")


def _handle_today_request(sender_id: str, student: Dict[str, Any]):
    send_text_message(sender_id, "⏳ Loading today's schedule...")
    try:
        journey = portal.get_today_attendance_journey(student["username"], student["password"])
        msg = format_today_schedule(journey)
        send_text_message(sender_id, msg)
    except Exception as e:
        logger.error("Error fetching timetable for bot: %s", e)
        send_text_message(sender_id, "⚠️ Error retrieving today's schedule.")


def _handle_safe_leaves_request(sender_id: str, student: Dict[str, Any]):
    try:
        att = portal.get_attendance(student["username"], student["password"])
        if not att or not att.get("subjects"):
            send_text_message(sender_id, "⚠️ Attendance data unavailable.")
            return

        scenario = scenario_engine.calculate_safe_leaves(att, target_attendance=75.0)
        msg = format_safe_leaves(scenario)
        send_text_message(sender_id, msg)
    except Exception as e:
        logger.error("Error calculating safe leaves for bot: %s", e)
        send_text_message(sender_id, "⚠️ Error calculating safe leaves.")


def _handle_target_request(sender_id: str, student: Dict[str, Any], target_pct: float):
    try:
        att = portal.get_attendance(student["username"], student["password"])
        if not att or not att.get("subjects"):
            send_text_message(sender_id, "⚠️ Attendance data unavailable.")
            return

        scenario = scenario_engine.calculate_target_attendance(att, target_attendance=target_pct)
        msg = format_target_calculation(scenario)
        send_text_message(sender_id, msg)
    except Exception as e:
        logger.error("Error calculating target for bot: %s", e)
        send_text_message(sender_id, "⚠️ Error calculating target attendance.")


def _handle_conversational_state(sender_id: str, raw_text: str, state_info: Dict[str, Any]) -> bool:
    # Reserved for interactive multi-step prompts if needed
    return False
