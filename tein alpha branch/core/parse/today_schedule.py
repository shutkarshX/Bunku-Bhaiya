from typing import Any

from core.schemas.errors import ParseError
from core.schemas.today_schedule import TodayScheduleSlot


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


def _opt_list(item: dict[str, Any], key: str) -> list[Any]:
    val = item.get(key)
    if val is None:
        return []
    if not isinstance(val, list):
        raise TypeError(f"{key} must be list, got {type(val).__name__}")
    return val


def parse_today_schedule(raw_data: Any) -> list[TodayScheduleSlot]:
    """Parse raw JSON from NIET homepage today's schedule into TodayScheduleSlot models.

    Raises:
        ParseError: When container shape is invalid or slot timing fields are missing.
    """
    if not isinstance(raw_data, list):
        raise ParseError(
            f"Expected list for today's schedule response, got {type(raw_data).__name__}"
        )

    slots: list[TodayScheduleSlot] = []

    for outer_idx, container in enumerate(raw_data):
        if not isinstance(container, dict) or "timetable" not in container:
            raise ParseError(
                f"Expected dict with 'timetable' key at index {outer_idx}"
            )
        timetable = container["timetable"]
        if not isinstance(timetable, list):
            raise ParseError(
                f"Expected 'timetable' to be a list at index {outer_idx}, got {type(timetable).__name__}"
            )

        for idx, item in enumerate(timetable):
            if not isinstance(item, dict):
                raise ParseError(
                    f"Timetable slot at index {idx} is not a dictionary: {type(item).__name__}"
                )

            try:
                slots.append(
                    TodayScheduleSlot(
                        start_time=_req_str(item, "startTimeHHMMA"),
                        end_time=_req_str(item, "endTimeHHMMA"),
                        timetable_id=_opt_str(
                            item, "instituteCourseBatchSemesterConductedTimeTableId"
                        ),
                        subjectwise_batch_id=_opt_str(item, "subjectWisebatchId"),
                        subject_id=_opt_str(item, "subjectId"),
                        subject_short_name=_opt_str(item, "subShortName"),
                        subject_code=_opt_str(item, "sub"),
                        start_time_24h=_opt_str(item, "startTimeHM"),
                        end_time_24h=_opt_str(item, "endTimeHM"),
                        lecture_description=_opt_str(item, "lecDesc"),
                        recess=_opt_str(item, "recess"),
                        room=_opt_str(item, "infraName"),
                        infra_type=_opt_str(item, "infraType"),
                        documents=_opt_list(item, "documents"),
                        documents_uploaded=_opt_list(item, "documentUpl"),
                        raw=item,
                    )
                )
            except (KeyError, TypeError, ValueError) as err:
                raise ParseError(
                    f"Failed to parse today's schedule slot at index {idx}: {err}"
                ) from err

    return slots
