from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LectureLog(BaseModel):
    """Clean representation of a single dated lecture attendance log entry."""

    model_config = ConfigDict(frozen=True)

    lecture_date: str
    start_time: str
    end_time: str
    mark: str
    session_no: str = ""
    consecutive_lectures: int = 1
    makeup_label: str = ""
    raw: dict[str, Any] = Field(default_factory=dict)
