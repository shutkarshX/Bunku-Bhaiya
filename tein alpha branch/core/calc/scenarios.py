from typing import Literal

from core.calc.attendance import calculate_percentage

UnfreezedMode = Literal["ignore", "present", "absent"]


def effective_counts(
    attended: int,
    held: int,
    *,
    approved_leaves: int = 0,
    unfreezed: int = 0,
    include_leaves: bool = True,
    unfreezed_mode: UnfreezedMode = "ignore",
) -> tuple[int, int]:
    """Adjust (attended, held) counts according to user toggle choices.

    Approved leaves default to ON (actual counts) and unfreezed defaults to OFF.
    Callers can pass per-subject counts or AttendanceTotals counts interchangeably.
    """
    adj_attended = attended
    adj_held = held

    if include_leaves:
        adj_attended += max(0, approved_leaves)

    safe_unfreezed = max(0, unfreezed)
    if unfreezed_mode == "present":
        adj_attended += safe_unfreezed
        adj_held += safe_unfreezed
    elif unfreezed_mode == "absent":
        adj_held += safe_unfreezed
    elif unfreezed_mode != "ignore":
        raise ValueError(f"Unsupported unfreezed_mode: {unfreezed_mode}")

    return adj_attended, adj_held


def project_attendance(
    attended: int,
    held: int,
    *,
    attend_next: int = 0,
    skip_next: int = 0,
) -> tuple[int, int, float]:
    """Project (new_attended, new_held, new_percentage) after upcoming classes."""
    if attend_next < 0 or skip_next < 0:
        raise ValueError("attend_next and skip_next must be non-negative")

    new_attended = attended + attend_next
    new_held = held + attend_next + skip_next
    return new_attended, new_held, calculate_percentage(new_attended, new_held)
