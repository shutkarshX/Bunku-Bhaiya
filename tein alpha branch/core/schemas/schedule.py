from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ScheduleSlot(BaseModel):
    """Clean representation of one schedule slot from NIET's course timetable.

    Maps all 22 keys returned by /stu_getStudentScheduleList.json to GLOSSARY.md
    names, preserving the original raw dictionary in `raw`.
    """

    model_config = ConfigDict(frozen=True)

    # Core required schedule & subject fields (6)
    lecture_date: str
    day_name: str
    start_time: str
    end_time: str
    subject_code: str
    subject_name: str

    # Optional metadata, faculty & links (16)
    timetable_id: int | None = None
    sub_batch_id: int | None = None
    lecture_type: str = ""
    room: str = ""
    session_no: str = ""
    faculty_name: str = ""
    emp_id: str = ""
    employee_id: str = ""
    employee_id_1: str = ""
    employee_id_2: str = ""
    employee_id_3: str = ""
    prerequisites: str = ""
    external_web_events_id: str = ""
    shared_link: str = ""
    shared_status: str = ""
    guest_lecture_description: str = ""

    raw: dict[str, Any] = Field(default_factory=dict)
