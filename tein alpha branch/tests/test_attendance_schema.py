import json
import os
from typing import Any

import pytest
from core.schemas.attendance import SubjectAttendance
from pydantic import ValidationError

FIXTURE_PATH = os.path.join(
    os.path.dirname(__file__), "fixtures", "attendance_sample.json"
)

PORTAL_TO_SCHEMA_FIELD: dict[str, str] = {
    "subjectId": "subject_id",
    "subjectCode": "subject_code",
    "subjectName": "subject_name",
    "attendedLecture": "attended",
    "absentLecture": "absent",
    "totalWithOutMakeupLectureCount": "held",
    "percentageOfLec": "percentage",
    "totalUnFreezedAttendance": "unfreezed",
    "stdAttLeaveCount": "approved_leaves",
    "medicalLeave": "medical_leave",
    "specialLeave": "special_leave",
    "instituteLevelLeave": "institute_leave",
    "tatalLeave": "total_leave",
    "facultyName": "faculty_name",
    "totalNoOFSession": "planned_sessions",
    "stdAttPresentCount": "student_present_count",
    "stdAttAbsentCount": "student_absent_count",
    "semesterId": "semester_id",
    "semesterName": "semester_name",
    "studentId": "student_id",
    "subjectwiseBatchId": "subjectwise_batch_id",
    "subjectwiseStudentId": "subjectwise_student_id",
    "encoSubjectId": "enco_subject_id",
    "encoSubBatchId": "enco_sub_batch_id",
    "encoSubjectwiseStudentId": "enco_subjectwise_student_id",
    "studentLockStatus": "is_locked",
    "hidePresentODML": "hide_present_odml",
    "showAttCappingProgWise": "show_att_capping",
}

INTENTIONALLY_RAW_ONLY: set[str] = set()


def _load_fixture() -> list[dict[str, Any]]:
    with open(FIXTURE_PATH, encoding="utf-8") as f:
        return json.load(f)


def test_subject_attendance_schema_instantiation_all_28_fields():
    raw_list = _load_fixture()
    assert len(raw_list) == 16
    sample = raw_list[1]

    subject = SubjectAttendance(
        subject_id=sample["subjectId"],
        subject_code=sample["subjectCode"],
        subject_name=sample["subjectName"],
        attended=sample["attendedLecture"],
        absent=sample["absentLecture"],
        held=sample["totalWithOutMakeupLectureCount"],
        percentage=sample["percentageOfLec"],
        unfreezed=sample["totalUnFreezedAttendance"],
        approved_leaves=sample["stdAttLeaveCount"],
        medical_leave=sample["medicalLeave"],
        special_leave=sample["specialLeave"],
        institute_leave=sample["instituteLevelLeave"],
        total_leave=sample["tatalLeave"],
        faculty_name=sample["facultyName"],
        planned_sessions=sample["totalNoOFSession"],
        student_present_count=sample["stdAttPresentCount"],
        student_absent_count=sample["stdAttAbsentCount"],
        semester_id=sample["semesterId"],
        semester_name=sample["semesterName"],
        student_id=sample["studentId"],
        subjectwise_batch_id=sample["subjectwiseBatchId"],
        subjectwise_student_id=sample["subjectwiseStudentId"],
        enco_subject_id=str(sample["encoSubjectId"]),
        enco_sub_batch_id=str(sample["encoSubBatchId"]),
        enco_subjectwise_student_id=str(sample["encoSubjectwiseStudentId"]),
        is_locked=sample["studentLockStatus"],
        hide_present_odml=sample["hidePresentODML"],
        show_att_capping=sample["showAttCappingProgWise"],
        raw=sample,
    )

    assert subject.subject_code == sample["subjectCode"]
    assert subject.attended == 49
    assert subject.absent == 17
    assert subject.held == 66
    assert subject.percentage == 74.24
    assert subject.unfreezed == 0
    assert subject.approved_leaves == 0
    assert subject.raw == sample


def test_subject_attendance_required_vs_optional_defaults():
    minimal = SubjectAttendance(
        subject_id=101,
        subject_code="SUB101",
        subject_name="Subject A",
        attended=10,
        absent=2,
        held=12,
        percentage=83.33,
        unfreezed=0,
        approved_leaves=0,
        medical_leave=0,
        special_leave=0,
        institute_leave=0,
        total_leave=0,
    )
    assert minimal.faculty_name == ""
    assert minimal.semester_id is None
    assert minimal.is_locked is False

    # Omitting freeze or leaves must fail loudly
    with pytest.raises(ValidationError):
        SubjectAttendance(  # type: ignore[call-arg]
            subject_id=101,
            subject_code="SUB101",
            subject_name="Subject A",
            attended=10,
            absent=2,
            held=12,
            percentage=83.33,
        )


def test_fixture_keys_are_all_mapped_without_silent_drops():
    raw_list = _load_fixture()
    fixture_keys = {key for item in raw_list for key in item}
    accounted_keys = set(PORTAL_TO_SCHEMA_FIELD.keys()) | INTENTIONALLY_RAW_ONLY

    assert fixture_keys <= accounted_keys
    assert set(PORTAL_TO_SCHEMA_FIELD.values()) <= set(
        SubjectAttendance.model_fields.keys()
    )
