import json
import os
from typing import Any

import pytest
from core.parse.attendance import parse_attendance
from core.schemas.errors import ParseError

FIXTURE_PATH = os.path.join(
    os.path.dirname(__file__), "fixtures", "attendance_sample.json"
)


def _load_fixture() -> list[dict[str, Any]]:
    with open(FIXTURE_PATH, encoding="utf-8") as f:
        return json.load(f)


def test_parse_attendance_success_with_fixture():
    raw_fixture = _load_fixture()
    subjects = parse_attendance(raw_fixture)

    assert len(subjects) == 16
    first = subjects[1]
    assert first.attended == 49
    assert first.absent == 17
    assert first.held == 66
    assert first.percentage == 74.24
    assert first.unfreezed == 0
    assert first.approved_leaves == 0
    assert first.planned_sessions == 500
    assert first.is_locked is False
    assert first.raw == raw_fixture[1]


def test_parse_attendance_allows_missing_optional_fields():
    minimal_payload = [
        {
            "subjectId": 101,
            "subjectCode": "SUB101",
            "subjectName": "Subject A",
            "attendedLecture": 10,
            "absentLecture": 2,
            "totalWithOutMakeupLectureCount": 12,
            "percentageOfLec": 83.33,
            "totalUnFreezedAttendance": 0,
            "stdAttLeaveCount": 0,
            "medicalLeave": 0,
            "specialLeave": 0,
            "instituteLevelLeave": 0,
            "tatalLeave": 0,
        }
    ]
    subjects = parse_attendance(minimal_payload)
    assert len(subjects) == 1
    assert subjects[0].faculty_name == ""
    assert subjects[0].semester_id is None
    assert subjects[0].is_locked is False


def test_parse_attendance_missing_required_freeze_raises():
    missing_freeze = {
        "subjectId": 101,
        "subjectCode": "SUB101",
        "subjectName": "Subject A",
        "attendedLecture": 10,
        "absentLecture": 2,
        "totalWithOutMakeupLectureCount": 12,
        "percentageOfLec": 83.33,
        "stdAttLeaveCount": 0,
        "medicalLeave": 0,
        "specialLeave": 0,
        "instituteLevelLeave": 0,
        "tatalLeave": 0,
    }
    with pytest.raises(ParseError) as exc_info:
        parse_attendance([missing_freeze])
    assert "missing or invalid field" in str(exc_info.value)


def test_parse_attendance_rejects_non_list():
    with pytest.raises(ParseError) as exc_info:
        parse_attendance({"not": "a list"})
    assert "Expected list" in str(exc_info.value)


def test_parse_attendance_rejects_non_dict_element():
    with pytest.raises(ParseError) as exc_info:
        parse_attendance(["not a dict"])
    assert "not a dictionary" in str(exc_info.value)
