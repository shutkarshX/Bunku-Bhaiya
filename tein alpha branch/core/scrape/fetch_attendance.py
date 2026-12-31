from typing import Any

from core.scrape.client import PortalClient

COURSE_PAGE_PATH = "/studentCourses.htm"
ATTENDANCE_PATH = "/stu_getStudentBatchCourseAttendanceList.json"


def fetch_attendance(
    client: PortalClient,
    *,
    capacity: str,
    batch_ids: str,
    student_ids: str,
) -> Any:
    """Fetch raw attendance data from NIET ERP for the given semester IDs.

    Prerequisite: Visits /studentCourses.htm first to initialize course context
    in the server-side session (cached if already visited by client), then
    executes the attendance GET request with query parameters.
    """
    client.visit(COURSE_PAGE_PATH)

    params = {
        "batchsemestercapacity": capacity,
        "subejctwiseBatchIds": batch_ids,
        "subjectwisestudentids": student_ids,
    }

    return client.get_json(ATTENDANCE_PATH, params=params)
