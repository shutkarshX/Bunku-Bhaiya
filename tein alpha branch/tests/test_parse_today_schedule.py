from typing import Any

import pytest
from core.parse.today_schedule import parse_today_schedule
from core.schemas.errors import ParseError


def test_parse_today_schedule_success():
    raw_payload: list[dict[str, Any]] = [
        {
            "timetable": [
                {
                    "instituteCourseBatchSemesterConductedTimeTableId": "90001",
                    "subjectWisebatchId": "2001",
                    "subjectId": "101",
                    "subShortName": "SUB101",
                    "sub": "SUB101",
                    "startTimeHM": "09:10:00",
                    "endTimeHM": "10:00:00",
                    "recess": "",
                    "infraType": "",
                    "lecDesc": "PT",
                    "infraName": "",
                    "startTimeHHMMA": "09:10 AM",
                    "endTimeHHMMA": "10:00 AM",
                    "documents": [],
                    "documentUpl": [],
                }
            ]
        }
    ]

    slots = parse_today_schedule(raw_payload)
    assert len(slots) == 1
    assert slots[0].subject_code == "SUB101"
    assert slots[0].lecture_description == "PT"
    assert slots[0].start_time == "09:10 AM"
    assert slots[0].end_time == "10:00 AM"
    assert slots[0].raw == raw_payload[0]["timetable"][0]


def test_parse_today_schedule_empty_cases():
    assert parse_today_schedule([]) == []
    assert parse_today_schedule([{"timetable": []}]) == []


def test_parse_today_schedule_allows_recess_or_sparse_slot():
    raw_payload = [
        {
            "timetable": [
                {
                    "startTimeHHMMA": "01:00 PM",
                    "endTimeHHMMA": "01:30 PM",
                    "recess": "LUNCH",
                }
            ]
        }
    ]
    slots = parse_today_schedule(raw_payload)
    assert len(slots) == 1
    assert slots[0].recess == "LUNCH"
    assert slots[0].subject_code == ""
    assert slots[0].documents == []


def test_parse_today_schedule_rejects_bad_outer_shape():
    with pytest.raises(ParseError):
        parse_today_schedule({"timetable": []})

    with pytest.raises(ParseError):
        parse_today_schedule([{"wrong_key": []}])

    with pytest.raises(ParseError):
        parse_today_schedule([{"timetable": "not a list"}])


def test_parse_today_schedule_missing_timing_raises():
    with pytest.raises(ParseError) as exc_info:
        parse_today_schedule([{"timetable": [{"sub": "SUB101"}]}])
    assert "Failed to parse today's schedule slot" in str(exc_info.value)
