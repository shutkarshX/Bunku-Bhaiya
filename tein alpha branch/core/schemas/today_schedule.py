from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class TodayScheduleSlot(BaseModel):
    """Clean representation of one slot from NIET's homepage today's schedule.

    Maps all 15 keys from /stu_getTodaysScheduleForStudentLoggedIn.json `timetable`
    entries to GLOSSARY.md names, keeping the original dict in `raw`.
    """

    model_config = ConfigDict(frozen=True)

    # Core required timing fields
    start_time: str
    end_time: str

    # Optional slot & metadata fields (13) — safe defaults for recess/sparse rows
    timetable_id: str = ""
    subjectwise_batch_id: str = ""
    subject_id: str = ""
    subject_short_name: str = ""
    subject_code: str = ""
    start_time_24h: str = ""
    end_time_24h: str = ""
    lecture_description: str = ""
    recess: str = ""
    room: str = ""
    infra_type: str = ""
    documents: list[Any] = Field(default_factory=list)
    documents_uploaded: list[Any] = Field(default_factory=list)

    raw: dict[str, Any] = Field(default_factory=dict)
