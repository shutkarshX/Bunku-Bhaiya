import pytest
from core.parse.lecture_log import parse_lecture_logs
from core.schemas.errors import ParseError


def test_parse_lecture_logs_success():
    raw_logs = [
        {
            "Date": "Jul 14, 2026",
            "presenty": "P",
            "stime": "09:10 AM",
            "etime": "10:00 AM",
            "sessionNo": "1",
            "noOfConsicativeLectur": "1",
            "isMackupClass": "",
        },
        {
            "Date": "Jul 16, 2026",
            "presenty": "A",
            "stime": "09:10 AM",
            "etime": "10:00 AM",
            "sessionNo": "2",
            "noOfConsicativeLectur": "2",
            "isMackupClass": "Makeup",
        },
    ]

    logs = parse_lecture_logs(raw_logs)
    assert len(logs) == 2
    assert logs[0].lecture_date == "Jul 14, 2026"
    assert logs[0].mark == "P"
    assert logs[0].consecutive_lectures == 1
    assert logs[1].mark == "A"
    assert logs[1].consecutive_lectures == 2
    assert logs[1].makeup_label == "Makeup"
    assert logs[1].raw == raw_logs[1]


def test_parse_lecture_logs_empty_list():
    assert parse_lecture_logs([]) == []


def test_parse_lecture_logs_allows_missing_optional_fields():
    raw_logs = [
        {
            "Date": "Jul 14, 2026",
            "stime": "09:10 AM",
            "etime": "10:00 AM",
            "presenty": "",
        }
    ]
    logs = parse_lecture_logs(raw_logs)
    assert len(logs) == 1
    assert logs[0].mark == ""
    assert logs[0].session_no == ""
    assert logs[0].consecutive_lectures == 1
    assert logs[0].makeup_label == ""


def test_parse_lecture_logs_rejects_non_list():
    with pytest.raises(ParseError) as exc_info:
        parse_lecture_logs({"not": "a list"})
    assert "Expected list" in str(exc_info.value)


def test_parse_lecture_logs_rejects_non_dict_item():
    with pytest.raises(ParseError) as exc_info:
        parse_lecture_logs(["bad"])
    assert "not a dictionary" in str(exc_info.value)


def test_parse_lecture_logs_missing_required_field_raises():
    with pytest.raises(ParseError) as exc_info:
        parse_lecture_logs([{"Date": "Jul 14, 2026"}])
    assert "missing or invalid field" in str(exc_info.value)
