from typing import Any

from core.schemas.errors import ParseError
from core.schemas.schedule import ScheduleSlot


def _req_str(item: dict[str, Any], key: str) -> str:
    val = item[key]
    if not isinstance(val, str):
        raise TypeError(f"{key} must be str, got {type(val).__name__}")
    return val


def _opt_str(item: dict[str, Any], key: str, default: str = "") -> str:
    val = item.get(key)
    if val is None:
        return default
    return val if isinstance(val, str) else str(val)


def _opt_int_or_none(item: dict[str, Any], key: str) -> int | None:
    val = item.get(key)
    if val is None or val == "":
        return None
    if isinstance(val, bool):
        raise TypeError(f"{key} must be int, got bool")
    return int(val)


def parse_schedule(raw_data: Any) -> list[ScheduleSlot]:
    """Parse raw JSON list from NIET course schedule into ScheduleSlot models.

    Raises:
        ParseError: When raw_data is not a list or required schedule fields are missing.
    """
    if not isinstance(raw_data, list):
        raise ParseError(
            f"Expected list of schedule slot dictionaries, got {type(raw_data).__name__}"
        )

    slots: list[ScheduleSlot] = []

    for idx, item in enumerate(raw_data):
        if not isinstance(item, dict):
            raise ParseError(
                f"Schedule item at index {idx} is not a dictionary: {type(item).__name__}"
            )

        try:
            slots.append(
                ScheduleSlot(
                    lecture_date=_req_str(item, "lectureDate"),
                    day_name=_req_str(item, "dayName"),
                    start_time=_req_str(item, "lecStartTime"),
                    end_time=_req_str(item, "lecEndTime"),
                    subject_code=_req_str(item, "subjectCode"),
                    subject_name=_req_str(item, "subjectName"),
                    timetable_id=_opt_int_or_none(
                        item, "instituteCourseBatchSemesterConductedTimetableId"
                    ),
                    sub_batch_id=_opt_int_or_none(item, "subBatchId"),
                    lecture_type=_opt_str(item, "lectureType"),
                    room=_opt_str(item, "classRoom"),
                    session_no=_opt_str(item, "sessionNo"),
                    faculty_name=_opt_str(item, "employeeName"),
                    emp_id=_opt_str(item, "empId"),
                    employee_id=_opt_str(item, "employeeId"),
                    employee_id_1=_opt_str(item, "employeeId1"),
                    employee_id_2=_opt_str(item, "employeeId2"),
                    employee_id_3=_opt_str(item, "employeeI3"),
                    prerequisites=_opt_str(item, "prerequisitesForlecture"),
                    external_web_events_id=_opt_str(item, "externalWebEventsId"),
                    shared_link=_opt_str(item, "sharedLink"),
                    shared_status=_opt_str(item, "sharedStatus"),
                    guest_lecture_description=_opt_str(item, "guestLecDescription"),
                    raw=item,
                )
            )
        except (KeyError, ValueError, TypeError) as err:
            raise ParseError(
                f"Failed to parse schedule slot at index {idx}: missing or invalid field ({err})"
            ) from err

    return slots
