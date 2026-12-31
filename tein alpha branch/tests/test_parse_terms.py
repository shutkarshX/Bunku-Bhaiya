from typing import Any

import pytest
from core.parse.terms import parse_terms, select_active_term
from core.schemas.errors import ParseError


def _make_term_dict(
    *,
    semester_id: int,
    name: str,
    is_active: bool,
    capacity: int = 500,
) -> dict[str, Any]:
    return {
        "terms": f"<option value={semester_id}>{name}</option>",
        "terms2": str(semester_id),
        "terms2Name": name,
        "terms2Status": is_active,
        "teachingStartDate": "Jul 01, 2026",
        "teachingEndDate": "Dec 31, 2026",
        "batchsemesterCapacity": capacity,
        "semesterId": semester_id,
        "subjectwiseStudentIds": "1001,1002",
        "subejctwiseBatchIds": "2001,2002",
        "subjectStudentAndBatchIds": "1001_2001,1002_2002",
    }


def test_parse_terms_and_select_active_success():
    raw_terms = [
        _make_term_dict(semester_id=1, name="SEM-I", is_active=False, capacity=600),
        _make_term_dict(semester_id=2, name="SEM-II", is_active=True, capacity=900),
    ]

    terms = parse_terms(raw_terms)
    assert len(terms) == 2
    assert terms[0].name == "SEM-I"
    assert terms[0].is_active is False
    assert terms[1].name == "SEM-II"
    assert terms[1].capacity == "900"

    active = select_active_term(terms)
    assert active.semester_id == 2
    assert active.batch_ids == "2001,2002"
    assert active.student_ids == "1001,1002"


def test_parse_terms_rejects_non_list():
    with pytest.raises(ParseError) as exc_info:
        parse_terms({"not": "a list"})
    assert "Expected list" in str(exc_info.value)


def test_parse_terms_rejects_non_dict_item():
    with pytest.raises(ParseError) as exc_info:
        parse_terms(["bad item"])
    assert "not a dictionary" in str(exc_info.value)


def test_parse_terms_rejects_missing_or_invalid_field():
    bad_item = _make_term_dict(semester_id=1, name="SEM-I", is_active=True)
    bad_item["terms2Status"] = "true"  # must be real bool, not string
    with pytest.raises(ParseError) as exc_info:
        parse_terms([bad_item])
    assert "missing or invalid field" in str(exc_info.value)


def test_select_active_term_raises_when_none_active():
    terms = parse_terms(
        [_make_term_dict(semester_id=1, name="SEM-I", is_active=False)]
    )
    with pytest.raises(ParseError) as exc_info:
        select_active_term(terms)
    assert "No active term found" in str(exc_info.value)


def test_select_active_term_raises_when_multiple_active():
    terms = parse_terms(
        [
            _make_term_dict(semester_id=1, name="SEM-I", is_active=True),
            _make_term_dict(semester_id=2, name="SEM-II", is_active=True),
        ]
    )
    with pytest.raises(ParseError) as exc_info:
        select_active_term(terms)
    assert "found 2" in str(exc_info.value)
