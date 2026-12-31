from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class Term(BaseModel):
    """Cleaned representation of one semester/term entry from NIET ERP."""

    model_config = ConfigDict(frozen=True)

    semester_id: int
    name: str
    is_active: bool
    teaching_start_date: str
    teaching_end_date: str
    capacity: str
    batch_ids: str
    student_ids: str
    student_batch_pairs: str
    raw: dict[str, Any] = Field(default_factory=dict)
