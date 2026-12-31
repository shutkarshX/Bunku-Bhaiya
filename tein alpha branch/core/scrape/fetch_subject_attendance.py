from typing import Any

from core.scrape.client import PortalClient

COURSE_PAGE_PATH = "/studentCourses.htm"
SUBJECT_ATTENDANCE_PATH = "/stu_getSubjectWiseStudentAttendance.json"


def fetch_subject_attendance(
    client: PortalClient,
    *,
    enco_subjectwise_student_id: str,
) -> Any:
    """Fetch raw dated lecture logs for one subject from NIET ERP.

    # UNKNOWN: Whether /studentCourses.htm must be visited on a fresh session before
    # calling this endpoint has not been tested live; visit() is cached per client.
    """
    client.visit(COURSE_PAGE_PATH)
    return client.get_json(
        SUBJECT_ATTENDANCE_PATH,
        params={"encoSubjectwiseStudentId": enco_subjectwise_student_id},
    )
