from collections.abc import Sequence
from typing import Any

from core.schemas.errors import ParseError
from core.schemas.terms import Term


def _require_str(item: dict[str, Any], key: str) -> str:
    value = item[key]
    if not isinstance(value, str):
        raise TypeError(f"{key} must be str, got {type(value).__name__}")
    return value


def parse_terms(raw_data: Any) -> list[Term]:
    """Parse raw JSON list from NIET ERP terms endpoint into Term models.

    Raises:
        ParseError: When raw_data is not a list or any item has missing/invalid fields.
    """
    if not isinstance(raw_data, list):
        raise ParseError(
            f"Expected list of term dictionaries, got {type(raw_data).__name__}"
        )

    parsed_terms: list[Term] = []

    for idx, item in enumerate(raw_data):
        if not isinstance(item, dict):
            raise ParseError(
                f"Term item at index {idx} is not a dictionary: {type(item).__name__}"
            )

        try:
            status = item["terms2Status"]
            if not isinstance(status, bool):
                raise TypeError(
                    f"terms2Status must be bool, got {type(status).__name__}"
                )

            capacity_int = int(item["batchsemesterCapacity"])

            term = Term(
                semester_id=int(item["semesterId"]),
                name=_require_str(item, "terms2Name"),
                is_active=status,
                teaching_start_date=_require_str(item, "teachingStartDate"),
                teaching_end_date=_require_str(item, "teachingEndDate"),
                capacity=str(capacity_int),
                batch_ids=_require_str(item, "subejctwiseBatchIds"),
                student_ids=_require_str(item, "subjectwiseStudentIds"),
                student_batch_pairs=_require_str(item, "subjectStudentAndBatchIds"),
                raw=item,
            )
            parsed_terms.append(term)
        except (KeyError, ValueError, TypeError) as err:
            raise ParseError(
                f"Failed to parse term at index {idx}: missing or invalid field ({err})"
            ) from err

    return parsed_terms


def select_active_term(terms: Sequence[Term]) -> Term:
    """Return the single active term from a parsed list of terms.

    # UNKNOWN: What terms2Status reports between semesters (when 0 or 2 terms
    # might be marked True) has not been observed yet; fail loudly with ParseError.
    """
    active = [term for term in terms if term.is_active]

    if len(active) == 1:
        return active[0]

    if not active:
        raise ParseError(
            "No active term found (expected exactly 1 term with is_active=True)"
        )

    raise ParseError(
        f"Expected exactly 1 active term, found {len(active)}"
    )
