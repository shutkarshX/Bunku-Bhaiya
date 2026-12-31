from typing import Any

from core.schemas.today_schedule import TodayScheduleSlot

PORTAL_TO_TODAY_FIELD: dict[str, str] = {
    "instituteCourseBatchSemesterConductedTimeTableId": "timetable_id",
    "subjectWisebatchId": "subjectwise_batch_id",
    "subjectId": "subject_id",
    "subShortName": "subject_short_name",
    "sub": "subject_code",
    "startTimeHM": "start_time_24h",
    "endTimeHM": "end_time_24h",
    "recess": "recess",
    "infraType": "infra_type",
    "lecDesc": "lecture_description",
    "infraName": "room",
    "startTimeHHMMA": "start_time",
    "endTimeHHMMA": "end_time",
    "documents": "documents",
    "documentUpl": "documents_uploaded",
}


def test_today_schedule_slot_instantiation_all_15_fields():
    sample: dict[str, Any] = {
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

    slot = TodayScheduleSlot(
        timetable_id=sample["instituteCourseBatchSemesterConductedTimeTableId"],
        subjectwise_batch_id=sample["subjectWisebatchId"],
        subject_id=sample["subjectId"],
        subject_short_name=sample["subShortName"],
        subject_code=sample["sub"],
        start_time_24h=sample["startTimeHM"],
        end_time_24h=sample["endTimeHM"],
        recess=sample["recess"],
        infra_type=sample["infraType"],
        lecture_description=sample["lecDesc"],
        room=sample["infraName"],
        start_time=sample["startTimeHHMMA"],
        end_time=sample["endTimeHHMMA"],
        documents=sample["documents"],
        documents_uploaded=sample["documentUpl"],
        raw=sample,
    )

    assert slot.subject_code == "SUB101"
    assert slot.lecture_description == "PT"
    assert slot.start_time == "09:10 AM"
    assert slot.end_time == "10:00 AM"
    assert slot.documents == []
    assert slot.raw == sample


def test_today_schedule_all_15_keys_mapped():
    assert set(PORTAL_TO_TODAY_FIELD.values()) <= set(
        TodayScheduleSlot.model_fields.keys()
    )
