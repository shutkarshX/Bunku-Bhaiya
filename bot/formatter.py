"""
bot/formatter.py — WhatsApp & Messenger Message Formatting for TEIN.

Formats attendance summaries, timetables, and What-If calculations into clean,
human-readable WhatsApp markdown with emojis and spacing.
"""

from typing import Dict, Any, List


def format_welcome(student_name: str = "") -> str:
    greeting = f"Hey *{student_name}*! 👋" if student_name else "Hey there! 👋"
    return (
        f"{greeting}\n\n"
        "Welcome to *TEIN Bot* — your college attendance companion.\n\n"
        "Here's what I can do for you:\n"
        "• *📊 Attendance* — View current total & subject percentages\n"
        "• *📅 Today* — See today's lectures & class status\n"
        "• *🛡️ Safe Leaves* — Calculate how many classes you can skip\n"
        "• *🎯 Target <N>* — Find classes needed to reach N%\n\n"
        "Type any command or tap an option below to start!"
    )


def format_home_attendance(state: Dict[str, Any], is_expired: bool = False) -> str:
    """
    Formats strictly the 3 core numbers from our site's home page:
    1. Portal Attendance
    2. Freeze / Unmarked Classes
    3. Effective Attendance
    """
    portal_pct = state.get("portal_percentage") if "portal_percentage" in state else state.get("portal", {}).get("percentage", 0.0)
    portal_present = state.get("portal_present") if "portal_present" in state else state.get("portal", {}).get("present", 0)
    portal_total = state.get("portal_total") if "portal_total" in state else state.get("portal", {}).get("total", 0)

    freeze_classes = state.get("freeze_classes") if "freeze_classes" in state else state.get("unmarked", 0)

    effective_pct = state.get("effective_percentage") if "effective_percentage" in state else state.get("effective", {}).get("percentage", 0.0)
    effective_present = state.get("effective_present") if "effective_present" in state else state.get("effective", {}).get("present", 0)
    effective_total = state.get("effective_total") if "effective_total" in state else state.get("effective", {}).get("total", 0)

    header = ""
    if is_expired:
        header = "⚠️ _Note: Your live session has expired (Remember Me is OFF)._\n_Showing your last recorded attendance:_\n\n"

    return (
        f"{header}"
        "📊 *TEIN Attendance*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"🏛️ *Portal:* {portal_pct:.1f}% ({portal_present}/{portal_total})\n"
        f"⏳ *Freeze Classes:* {freeze_classes}\n"
        f"⚡ *Effective:* {effective_pct:.1f}% ({effective_present}/{effective_total})"
    )


def format_attendance_summary(attendance: Dict[str, Any]) -> str:
    total = attendance.get("total_classes", 0)
    attended = attendance.get("attended_classes", 0)
    percentage = attendance.get("overall_percentage", 0.0)
    subjects = attendance.get("subjects", [])

    status_emoji = "🟢" if percentage >= 75 else ("🟡" if percentage >= 65 else "🔴")

    lines = [
        "📊 *TEIN Attendance Report*",
        "━━━━━━━━━━━━━━━━━━━━",
        f"Overall: *{percentage:.2f}%* {status_emoji}",
        f"Attended: *{attended}* / *{total}* classes\n",
        "*Subject Breakdown:*",
    ]

    for sub in subjects:
        name = sub.get("name", "Unknown")
        sub_pct = sub.get("percentage", 0.0)
        sub_att = sub.get("attended", 0)
        sub_tot = sub.get("total", 0)

        # Shorten long subject names for mobile chat readability
        short_name = name[:24] + "…" if len(name) > 25 else name
        dot = "🟢" if sub_pct >= 75 else "🔴"
        lines.append(f"{dot} *{short_name}*: {sub_pct:.1f}% ({sub_att}/{sub_tot})")

    lines.append("\n━━━━━━━━━━━━━━━━━━━━")
    lines.append("Reply *TODAY* for schedule or *BUNK* for safe leaves.")
    return "\n".join(lines)


def format_today_schedule(journey: Dict[str, Any]) -> str:
    schedule = journey.get("schedule", [])
    date_display = journey.get("date_display", "Today")
    no_classes = journey.get("no_classes", False)

    if no_classes or not schedule:
        return (
            f"📅 *Schedule for {date_display}*\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎉 *No classes scheduled!*\n"
            "Enjoy your day off or holiday."
        )

    lines = [
        f"📅 *Schedule for {date_display}*",
        "━━━━━━━━━━━━━━━━━━━━",
    ]

    present_count = journey.get("present_count", 0)
    absent_count = journey.get("absent_count", 0)
    remaining_count = journey.get("remaining_count", 0)

    lines.append(f"Status: {present_count} attended · {absent_count} skipped · {remaining_count} remaining\n")

    for slot in schedule:
        time = slot.get("time", "")
        subject = slot.get("subject", "Class")
        status = slot.get("statusLabel", "Upcoming")

        if status == "Present":
            icon = "✅"
        elif status == "Absent":
            icon = "❌"
        else:
            icon = "⏳"

        lines.append(f"{icon} *{time}*: {subject} ({status})")

    lines.append("━━━━━━━━━━━━━━━━━━━━")
    lines.append("Reply *ATTENDANCE* to see overall impact.")
    return "\n".join(lines)


def format_safe_leaves(result: Dict[str, Any]) -> str:
    target = result.get("target_attendance", 75)
    current = result.get("starting", {}).get("percentage", 0.0)
    max_leave = result.get("maximum_leave", 0)
    days = result.get("maximum_leave_days", 0)
    extra_classes = result.get("maximum_leave_remaining_classes", 0)

    if current < target:
        return (
            f"🛡️ *Safe Leaves Margin ({target}% Threshold)*\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            f"⚠️ Your attendance is currently *{current:.2f}%* (below {target}%).\n\n"
            "You cannot skip any classes right now without falling further behind.\n"
            "Focus on attending your next classes to recover your attendance!"
        )

    return (
        f"🛡️ *Safe Leaves Margin ({target}% Threshold)*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"Current: *{current:.2f}%*\n"
        f"Bunk Allowance: *{max_leave} classes* safely 🎉\n\n"
        f"Equivalent to ~*{days} full day(s)* + *{extra_classes} class(es)*.\n"
        f"Projected attendance after using safe leaves: *{result.get('projected_percentage', target):.2f}%*."
    )


def format_target_calculation(result: Dict[str, Any]) -> str:
    target = result.get("target_attendance", 75)
    current = result.get("starting", {}).get("percentage", 0.0)
    classes_needed = result.get("classes_needed", 0)
    days_needed = result.get("days_needed", 0)

    if current >= target:
        return (
            f"🎯 *Target Goal ({target}%)*\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            f"🎉 You are already at *{current:.2f}%*! (Goal of {target}% already reached).\n"
            "Reply *SAFE* to check how many classes you can skip."
        )

    return (
        f"🎯 *Target Goal ({target}%)*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"Current: *{current:.2f}%*\n"
        f"Target: *{target}%*\n\n"
        f"You need to attend *{classes_needed} consecutive classes* (~{days_needed} teaching days) without skipping to hit {target}%."
    )


def format_help() -> str:
    return (
        "🤖 *TEIN Bot Commands:*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "• *att* or *attendance* — Check live attendance records\n"
        "• *today* or *schedule* — Today's lecture timetable & status\n"
        "• *bunk* or *safe* — Maximum classes you can skip\n"
        "• *target 75* — Classes needed to reach 75%\n"
        "• *login* — Link your NIET ERP account\n"
        "• *logout* — Unlink your account\n"
        "• *help* — Show this menu"
    )
