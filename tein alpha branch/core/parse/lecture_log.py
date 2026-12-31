from typing import Any

from core.schemas.errors import ParseError
from core.schemas.lecture_log import LectureLog


def _req_str(item: dict[str, Any], key: str) -> str:
    val = item[key]
    if not isinstance(val, str):
        raise TypeError(f"{key} must be str, got {type(val).__name__}")
    return val


def _opt_str(item: dict[str, Any], key: str, default: str = "") -> str:
    val = item.get(key)
    if val is None:
        return default
    return val if isinstance(val, str) else str(val)


def _opt_positive_int(item: dict[str, Any], key: str, default: int = 1) -> int:
    val = item.get(key)
    if val is None or val == "":
        return default
    if isinstance(val, bool):
        raise TypeError(f"{key} must be int, got bool")
    return int(val)


def parse_lecture_logs(raw_data: Any) -> list[LectureLog]:
    """Parse raw JSON list from NIET ERP subject-wise attendance into LectureLog models.

    Raises:
        ParseError: When raw_data is not a list or items are missing required fields.
    """
    if not isinstance(raw_data, list):
        raise ParseError(
            f"Expected list of lecture log dictionaries, got {type(raw_data).__name__}"
        )

    logs: list[LectureLog] = []

    for idx, item in enumerate(raw_data):
        if not isinstance(item, dict):
            raise ParseError(
                f"Lecture log item at index {idx} is not a dictionary: {type(item).__name__}"
            )

        try:
            logs.append(
                LectureLog(
                    lecture_date=_req_str(item, "Date"),
                    start_time=_req_str(item, "stime"),
                    end_time=_req_str(item, "etime"),
                    mark=_req_str(item, "presenty"),
                    session_no=_opt_str(item, "sessionNo"),
                    consecutive_lectures=_opt_positive_int(
                        item, "noOfConsicativeLectur"
                    ),
                    makeup_label=_opt_str(item, "isMackupClass"),
                    raw=item,
                )
            )
        except (KeyError, ValueError, TypeError) as err:
            raise ParseError(
                f"Failed to parse lecture log at index {idx}: missing or invalid field ({err})"
            ) from err

    return logs
