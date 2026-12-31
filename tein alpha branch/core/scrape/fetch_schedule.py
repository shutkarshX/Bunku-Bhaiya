from datetime import date
from typing import Any

from core.scrape.client import PortalClient

COURSE_PAGE_PATH = "/studentCourses.htm"
SCHEDULE_PATH = "/stu_getStudentScheduleList.json"
_MONTH_ABBR = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)


def format_schedule_date(target_date: date) -> str:
    """Format date as 'MMM dd, yyyy' with zero-padded day (matches HAR requests)."""
    return f"{_MONTH_ABBR[target_date.month - 1]} {target_date.day:02d}, {target_date.year}"


def fetch_schedule(
    client: PortalClient,
    *,
    term_id: str,
    student_ids: str,
    start_date: date,
    end_date: date,
) -> Any:
    """Fetch raw date-range schedule list JSON from NIET ERP.

    # UNKNOWN: Whether /studentCourses.htm must be visited on a fresh session before
    # calling this endpoint has not been tested live; visit() is cached per client.
    """
    client.visit(COURSE_PAGE_PATH)
    params = {
        "termId": term_id,
        "subjectwisestudentids": student_ids,
        "startDate": format_schedule_date(start_date),
        "endDate": format_schedule_date(end_date),
    }
    return client.get_json(SCHEDULE_PATH, params=params)
