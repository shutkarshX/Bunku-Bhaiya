from core.schemas.terms import Term


def test_term_schema_instantiation():
    raw_entry = {
        "terms": "<option selected value=3>SEM-III</option>",
        "terms2": "3",
        "terms2Name": "SEM-III",
        "terms2Status": True,
        "teachingStartDate": "Jun 20, 2026",
        "teachingEndDate": "Jan 31, 2027",
        "batchsemesterCapacity": 999,
        "semesterId": 3,
        "subjectwiseStudentIds": "1001,1002",
        "subejctwiseBatchIds": "2001,2002",
        "subjectStudentAndBatchIds": "1001_2001,1002_2002",
    }

    term = Term(
        semester_id=raw_entry["semesterId"],
        name=raw_entry["terms2Name"],
        is_active=raw_entry["terms2Status"],
        teaching_start_date=raw_entry["teachingStartDate"],
        teaching_end_date=raw_entry["teachingEndDate"],
        capacity=str(raw_entry["batchsemesterCapacity"]),
        batch_ids=raw_entry["subejctwiseBatchIds"],
        student_ids=raw_entry["subjectwiseStudentIds"],
        student_batch_pairs=raw_entry["subjectStudentAndBatchIds"],
        raw=raw_entry,
    )

    assert term.semester_id == 3
    assert term.name == "SEM-III"
    assert term.is_active is True
    assert term.capacity == "999"
    assert term.batch_ids == "2001,2002"
    assert term.student_ids == "1001,1002"
    assert term.raw == raw_entry
