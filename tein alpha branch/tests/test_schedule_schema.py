from typing import Any

from core.schemas.schedule import ScheduleSlot

PORTAL_TO_SCHEDULE_FIELD: dict[str, str] = {
    "instituteCourseBatchSemesterConductedTimetableId": "timetable_id",
    "subBatchId": "sub_batch_id",
    "lectureType": "lecture_type",
    "lectureDate": "lecture_date",
    "dayName": "day_name",
    "classRoom": "room",
    "lecStartTime": "start_time",
    "lecEndTime": "end_time",
    "sessionNo": "session_no",
    "empId": "emp_id",
    "employeeId": "employee_id",
    "employeeId1": "employee_id_1",
    "employeeId2": "employee_id_2",
    "employeeI3": "employee_id_3",
    "prerequisitesForlecture": "prerequisites",
    "externalWebEventsId": "external_web_events_id",
    "sharedLink": "shared_link",
    "guestLecDescription": "guest_lecture_description",
    "subjectName": "subject_name",
    "subjectCode": "subject_code",
    "employeeName": "faculty_name",
    "sharedStatus": "shared_status",
}


def test_schedule_slot_instantiation_all_22_fields():
    sample: dict[str, Any] = {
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

    slot = ScheduleSlot(
        timetable_id=sample["instituteCourseBatchSemesterConductedTimetableId"],
        sub_batch_id=sample["subBatchId"],
        lecture_type=sample["lectureType"],
        lecture_date=sample["lectureDate"],
        day_name=sample["dayName"],
        room=sample["classRoom"],
        start_time=sample["lecStartTime"],
        end_time=sample["lecEndTime"],
        session_no=sample["sessionNo"],
        emp_id=sample["empId"],
        employee_id=sample["employeeId"],
        employee_id_1=sample["employeeId1"],
        employee_id_2=sample["employeeId2"],
        employee_id_3=sample["employeeI3"],
        prerequisites=sample["prerequisitesForlecture"],
        external_web_events_id=sample["externalWebEventsId"],
        shared_link=sample["sharedLink"],
        guest_lecture_description=sample["guestLecDescription"],
        subject_name=sample["subjectName"],
        subject_code=sample["subjectCode"],
        faculty_name=sample["employeeName"],
        shared_status=sample["sharedStatus"],
        raw=sample,
    )

    assert slot.subject_code == "SUB101"
    assert slot.faculty_name == "Prof. Teacher A"
    assert slot.room == "CR-101"
    assert slot.timetable_id == 90001
    assert slot.raw == sample


def test_schedule_all_22_keys_mapped():
    assert set(PORTAL_TO_SCHEDULE_FIELD.values()) <= set(
        ScheduleSlot.model_fields.keys()
    )
