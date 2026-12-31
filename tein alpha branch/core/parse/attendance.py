from typing import Any

from core.schemas.attendance import SubjectAttendance
from core.schemas.errors import ParseError


def _req_int(item: dict[str, Any], key: str) -> int:
    val = item[key]
    if isinstance(val, bool):
        raise TypeError(f"{key} must be int, got bool")
    return int(val)


def _req_float(item: dict[str, Any], key: str) -> float:
    val = item[key]
    if isinstance(val, bool):
        raise TypeError(f"{key} must be float, got bool")
    return float(val)


def _req_str(item: dict[str, Any], key: str) -> str:
    val = item[key]
    if not isinstance(val, str):
        raise TypeError(f"{key} must be str, got {type(val).__name__}")
    return val


def _opt_int(item: dict[str, Any], key: str, default: int = 0) -> int:
    val = item.get(key)
    if val is None:
        return default
    if isinstance(val, bool):
        raise TypeError(f"{key} must be int, got bool")
    return int(val)


def _opt_int_or_none(item: dict[str, Any], key: str) -> int | None:
    val = item.get(key)
    if val is None:
        return None
    if isinstance(val, bool):
        raise TypeError(f"{key} must be int, got bool")
    return int(val)


def _opt_str(item: dict[str, Any], key: str, default: str = "") -> str:
    val = item.get(key)
    if val is None:
        return default
    if not isinstance(val, str):
        return str(val)
    return val


def _opt_bool(item: dict[str, Any], key: str, default: bool = False) -> bool:
    val = item.get(key)
    if val is None:
        return default
    if not isinstance(val, bool):
        raise TypeError(f"{key} must be bool, got {type(val).__name__}")
    return val


def parse_attendance(raw_data: Any) -> list[SubjectAttendance]:
    """Parse raw JSON list from NIET ERP into validated SubjectAttendance models.

    Raises:
        ParseError: When raw_data is not a list or required fields are missing/invalid.
    """
    if not isinstance(raw_data, list):
        raise ParseError(
            f"Expected list of subject attendance dictionaries, got {type(raw_data).__name__}"
        )

    parsed_subjects: list[SubjectAttendance] = []

    for idx, item in enumerate(raw_data):
        if not isinstance(item, dict):
            raise ParseError(
                f"Item at index {idx} is not a dictionary: {type(item).__name__}"
            )

        try:
            subject = SubjectAttendance(
                subject_id=_req_int(item, "subjectId"),
                subject_code=_req_str(item, "subjectCode"),
                subject_name=_req_str(item, "subjectName"),
                attended=_req_int(item, "attendedLecture"),
                absent=_req_int(item, "absentLecture"),
                held=_req_int(item, "totalWithOutMakeupLectureCount"),
                percentage=_req_float(item, "percentageOfLec"),
                unfreezed=_req_int(item, "totalUnFreezedAttendance"),
                approved_leaves=_req_int(item, "stdAttLeaveCount"),
                medical_leave=_req_int(item, "medicalLeave"),
                special_leave=_req_int(item, "specialLeave"),
                institute_leave=_req_int(item, "instituteLevelLeave"),
                total_leave=_req_int(item, "tatalLeave"),
                faculty_name=_opt_str(item, "facultyName"),
                planned_sessions=_opt_int(item, "totalNoOFSession"),
                student_present_count=_opt_int(item, "stdAttPresentCount"),
                student_absent_count=_opt_int(item, "stdAttAbsentCount"),
                semester_id=_opt_int_or_none(item, "semesterId"),
                semester_name=_opt_str(item, "semesterName"),
                student_id=_opt_int_or_none(item, "studentId"),
                subjectwise_batch_id=_opt_int_or_none(item, "subjectwiseBatchId"),
                subjectwise_student_id=_opt_int_or_none(item, "subjectwiseStudentId"),
                enco_subject_id=_opt_str(item, "encoSubjectId"),
                enco_sub_batch_id=_opt_str(item, "encoSubBatchId"),
                enco_subjectwise_student_id=_opt_str(item, "encoSubjectwiseStudentId"),
                is_locked=_opt_bool(item, "studentLockStatus"),
                hide_present_odml=_opt_bool(item, "hidePresentODML"),
                show_att_capping=_opt_bool(item, "showAttCappingProgWise"),
                raw=item,
            )
            parsed_subjects.append(subject)
        except (KeyError, ValueError, TypeError) as err:
            raise ParseError(
                f"Failed to parse subject attendance at index {idx}: missing or invalid field ({err})"
            ) from err

    return parsed_subjects
