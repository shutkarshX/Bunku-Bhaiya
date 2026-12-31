from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SubjectAttendance(BaseModel):
    """Clean domain representation of a subject's attendance record.

    Maps all 28 keys returned by NIET's /stu_getStudentBatchCourseAttendanceList.json
    to official GLOSSARY.md names, keeping `raw` untouched as well.

    Core metrics, freeze count, and leave counts (13 fields) are required so portal
    changes fail loudly. Minor metadata, identifiers, and UI flags (15 fields) have
    safe defaults.
    """

    model_config = ConfigDict(frozen=True)

    # Core required metrics & identity (7)
    subject_id: int
    subject_code: str
    subject_name: str
    attended: int
    absent: int
    held: int
    percentage: float

    # Freeze & leaves required counts (6)
    unfreezed: int
    approved_leaves: int
    medical_leave: int
    special_leave: int
    institute_leave: int
    total_leave: int

    # Optional metadata, mirror counts, identifiers & UI flags (15)
    faculty_name: str = ""
    planned_sessions: int = 0
    student_present_count: int = 0
    student_absent_count: int = 0
    semester_id: int | None = None
    semester_name: str = ""
    student_id: int | None = None
    subjectwise_batch_id: int | None = None
    subjectwise_student_id: int | None = None
    enco_subject_id: str = ""
    enco_sub_batch_id: str = ""
    enco_subjectwise_student_id: str = ""
    is_locked: bool = False
    hide_present_odml: bool = False
    show_att_capping: bool = False

    # Full raw ERP dictionary preserved untouched
    raw: dict[str, Any] = Field(default_factory=dict)
