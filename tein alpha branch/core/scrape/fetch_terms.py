from typing import Any

from core.scrape.client import PortalClient

COURSE_PAGE_PATH = "/studentCourses.htm"
TERMS_PATH = "/stu_getTermsOfStudentForCourceFile.json"


def fetch_terms(client: PortalClient) -> Any:
    """Fetch raw terms data from NIET ERP for the authenticated student.

    Prerequisite: Visits /studentCourses.htm first to initialize the student's
    course context in the server-side session, then requests terms JSON.
    """
    client.visit(COURSE_PAGE_PATH)
    return client.get_json(TERMS_PATH)
