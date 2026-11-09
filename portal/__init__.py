"""Modular portal package for NIET Cloud student attendance, timetables, and session state."""

from .exceptions import (
    PortalUnavailableError,
    PortalLoginError,
)

from .cache import (
    get_subject_details,
    clear_portal_session,
    get_portal_profile,
    is_portal_session_active,
)

from .client import (
    get_profile_photo_response,
    refresh_portal_attendance,
)

from .schedule import (
    load_subject_details,
    get_single_subject_detail,
    load_today_schedule,
    get_today_attendance_details,
    get_previous_teaching_day,
    get_today_attendance,
    get_attendance_for_date,
)

from .auth import (
    get_attendance,
)

__all__ = [
    "PortalUnavailableError",
    "PortalLoginError",
    "get_subject_details",
    "clear_portal_session",
    "get_portal_profile",
    "get_profile_photo_response",
    "refresh_portal_attendance",
    "load_subject_details",
    "get_single_subject_detail",
    "load_today_schedule",
    "get_today_attendance_details",
    "get_previous_teaching_day",
    "get_today_attendance",
    "get_attendance_for_date",
    "get_attendance",
]
