from core.schemas.lecture_log import LectureLog

PORTAL_TO_LECTURE_FIELD: dict[str, str] = {
    "Date": "lecture_date",
    "stime": "start_time",
    "etime": "end_time",
    "presenty": "mark",
    "sessionNo": "session_no",
    "noOfConsicativeLectur": "consecutive_lectures",
    "isMackupClass": "makeup_label",
}


def test_lecture_log_schema_instantiation():
    sample = {
        "Date": "Jul 14, 2026",
        "presenty": "P",
        "stime": "09:10 AM",
        "etime": "10:00 AM",
        "sessionNo": "1",
        "noOfConsicativeLectur": "1",
        "isMackupClass": "",
    }

    log = LectureLog(
        lecture_date=sample["Date"],
        start_time=sample["stime"],
        end_time=sample["etime"],
        mark=sample["presenty"],
        session_no=sample["sessionNo"],
        consecutive_lectures=int(sample["noOfConsicativeLectur"]),
        makeup_label=sample["isMackupClass"],
        raw=sample,
    )

    assert log.lecture_date == "Jul 14, 2026"
    assert log.start_time == "09:10 AM"
    assert log.end_time == "10:00 AM"
    assert log.mark == "P"
    assert log.session_no == "1"
    assert log.consecutive_lectures == 1
    assert log.makeup_label == ""
    assert log.raw == sample


def test_lecture_log_keys_all_mapped():
    assert set(PORTAL_TO_LECTURE_FIELD.values()) <= set(LectureLog.model_fields.keys())
