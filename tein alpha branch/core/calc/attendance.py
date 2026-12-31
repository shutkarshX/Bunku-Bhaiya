from collections.abc import Sequence
from dataclasses import dataclass

from core.schemas.attendance import SubjectAttendance


@dataclass(frozen=True)
class AttendanceTotals:
    """Aggregated attendance summary matching the portal's table totals row."""

    attended: int
    absent: int
    held: int
    unfreezed: int
    approved_leaves: int
    percentage: float


def calculate_percentage(attended: int, held: int) -> float:
    """Calculate attendance percentage (attended / held * 100).

    Returns 0.0 if no lectures have been held yet.
    """
    if held <= 0:
        return 0.0
    return round((attended / held) * 100.0, 2)


def calculate_effective_percentage(
    attended: int,
    held: int,
    approved_leaves: int = 0,
) -> float:
    """Calculate OD/ML effective percentage: (attended + approved_leaves) / held * 100.

    # UNKNOWN: NIET currently has showAttCappingProgWise=False and 0 leaves in captured
    # samples, so ERP capping rules (60% minimum / 15% cap on scheduled slots) are not
    # applied here until verified against live non-zero leave data.
    """
    return calculate_percentage(attended + approved_leaves, held)


def calculate_totals(subjects: Sequence[SubjectAttendance]) -> AttendanceTotals:
    """Sum attendance counts across subjects and compute overall percentage."""
    attended = sum(s.attended for s in subjects)
    absent = sum(s.absent for s in subjects)
    held = sum(s.held for s in subjects)
    unfreezed = sum(s.unfreezed for s in subjects)
    approved_leaves = sum(s.approved_leaves for s in subjects)

    return AttendanceTotals(
        attended=attended,
        absent=absent,
        held=held,
        unfreezed=unfreezed,
        approved_leaves=approved_leaves,
        percentage=calculate_percentage(attended, held),
    )
