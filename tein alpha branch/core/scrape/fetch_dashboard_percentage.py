from typing import Any

from core.scrape.client import PortalClient

HOME_PAGE_PATH = "/home.htm"
DASHBOARD_PERCENTAGE_PATH = "/stu_getStudentAttendancePercentageSP.json"


def fetch_dashboard_percentage(client: PortalClient) -> Any:
    """Fetch the raw overall attendance percentage from NIET ERP home endpoint.

    Prerequisite: Visits /home.htm first to initialize the home session context
    (cached if already visited by client), otherwise the endpoint returns an empty body.
    """
    client.visit(HOME_PAGE_PATH)
    return client.get_json(DASHBOARD_PERCENTAGE_PATH)
