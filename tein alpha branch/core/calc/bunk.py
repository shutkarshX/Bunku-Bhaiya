import math
from typing import Literal

HealthStatus = Literal["safe", "warning", "critical"]
DEFAULT_THRESHOLD = 75.0


def percentage_diff(percentage: float, threshold: float = DEFAULT_THRESHOLD) -> float:
    """Return signed percentage-point difference vs threshold (positive = buffer)."""
    return round(percentage - threshold, 2)


def can_bunk(attended: int, held: int, threshold: float = DEFAULT_THRESHOLD) -> int:
    """Return maximum lectures a student can miss while staying at or above threshold."""
    if held <= 0 or threshold <= 0.0:
        return 0
    if attended * 100.0 < threshold * held:
        return 0

    max_bunks = math.floor(((attended * 100.0) - (threshold * held)) / threshold)
    return max(0, max_bunks)


def must_attend(attended: int, held: int, threshold: float = DEFAULT_THRESHOLD) -> int:
    """Return consecutive lectures a student must attend to reach threshold.

    Returns 0 if already at or above threshold (or held <= 0).
    Returns -1 if threshold >= 100.0 and at least one lecture was already missed.
    """
    if held <= 0:
        return 0
    if attended * 100.0 >= threshold * held:
        return 0
    if threshold >= 100.0:
        return -1

    needed = math.ceil(((threshold * held) - (attended * 100.0)) / (100.0 - threshold))
    return max(0, needed)


def lecture_margin(
    attended: int, held: int, threshold: float = DEFAULT_THRESHOLD
) -> int:
    """Return signed lecture margin: +bunks available if safe, -lectures needed if short."""
    if held <= 0 or threshold <= 0.0:
        return 0
    if attended * 100.0 >= threshold * held:
        return can_bunk(attended, held, threshold)
    needed = must_attend(attended, held, threshold)
    return -needed if needed > 0 else 0


def determine_status(
    percentage: float, threshold: float = DEFAULT_THRESHOLD
) -> HealthStatus:
    """Categorize health status against threshold."""
    if percentage >= threshold:
        return "safe"
    if percentage >= (threshold - 10.0):
        return "warning"
    return "critical"
