from datetime import date
from typing import Any

from core.scrape.client import PortalClient

HOME_PAGE_PATH = "/home.htm"
TODAY_SCHEDULE_PATH = "/stu_getTodaysScheduleForStudentLoggedIn.json"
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


def format_today_schedule_date(target_date: date) -> str:
    """Format date as 'MMM d,yyyy' without zero-padding (matches studentHome.js)."""
    return f"{_MONTH_ABBR[target_date.month - 1]} {target_date.day},{target_date.year}"


def fetch_today_schedule(
    client: PortalClient,
    *,
    target_date: date | None = None,
) -> Any:
    """Fetch raw homepage today's schedule JSON from NIET ERP.

    # UNKNOWN: Whether /home.htm must be visited on a fresh session before calling
    # this endpoint has not been tested live; visit() is cached per client.
    """
    client.visit(HOME_PAGE_PATH)
    date_str = format_today_schedule_date(target_date or date.today())
    return client.get_json(TODAY_SCHEDULE_PATH, params={"date": date_str})
