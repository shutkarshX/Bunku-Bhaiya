from typing import Any

import pytest
from core.parse.schedule import parse_schedule
from core.schemas.errors import ParseError


def test_parse_schedule_success():
    raw_payload: list[dict[str, Any]] = [
        {
            "instituteCourseBatchSemesterConductedTimetableId": 90001,
            "subBatchId": 2001,
            "lectureType": "LECTURE",
            "lectureDate": "Nov 03, 2026",
            "dayName": "Tuesday",
            "classRoom": "CR-101",
            "lecStartTime": "09:10 AM",
            "lecEndTime": "10:00 AM",
            "sessionNo": "12",
            "empId": "EMP001",
            "employeeId": "EMP001",
            "employeeId1": "",
            "employeeId2": "",
            "employeeI3": "",
            "prerequisitesForlecture": "",
            "externalWebEventsId": "",
            "sharedLink": "",
            "guestLecDescription": "",
            "subjectName": "Subject A",
            "subjectCode": "SUB101",
            "employeeName": "Prof. Teacher A",
            "sharedStatus": "",
        }
    ]

    slots = parse_schedule(raw_payload)
    assert len(slots) == 1
    assert slots[0].subject_code == "SUB101"
    assert slots[0].subject_name == "Subject A"
    assert slots[0].faculty_name == "Prof. Teacher A"
    assert slots[0].timetable_id == 90001
    assert slots[0].room == "CR-101"
    assert slots[0].raw == raw_payload[0]


def test_parse_schedule_empty_list():
    assert parse_schedule([]) == []


def test_parse_schedule_allows_missing_optional_fields():
    minimal = [
        {
            "lectureDate": "Nov 03, 2026",
            "dayName": "Tuesday",
            "lecStartTime": "09:10 AM",
            "lecEndTime": "10:00 AM",
            "subjectCode": "SUB101",
            "subjectName": "Subject A",
        }
    ]
    slots = parse_schedule(minimal)
    assert len(slots) == 1
    assert slots[0].timetable_id is None
    assert slots[0].faculty_name == ""
    assert slots[0].room == ""


def test_parse_schedule_rejects_non_list():
    with pytest.raises(ParseError) as exc_info:
        parse_schedule({"not": "a list"})
    assert "Expected list" in str(exc_info.value)


def test_parse_schedule_rejects_non_dict_item():
    with pytest.raises(ParseError) as exc_info:
        parse_schedule(["bad"])
    assert "not a dictionary" in str(exc_info.value)


def test_parse_schedule_missing_required_field_raises():
    with pytest.raises(ParseError) as exc_info:
        parse_schedule([{"lectureDate": "Nov 03, 2026"}])
    assert "missing or invalid field" in str(exc_info.value)
