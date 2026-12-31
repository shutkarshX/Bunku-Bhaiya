from core.calc.attendance import calculate_percentage
from core.calc.bunk import (
    DEFAULT_THRESHOLD,
    can_bunk,
    must_attend,
    percentage_diff,
)


def test_default_threshold_constant():
    assert DEFAULT_THRESHOLD == 75.0


def test_percentage_diff():
    assert percentage_diff(74.24) == -0.76
    assert percentage_diff(78.0) == 3.0
    assert percentage_diff(74.24, threshold=80.0) == -5.76


def test_can_bunk_above_and_below_threshold():
    assert can_bunk(80, 80) == 26
    assert calculate_percentage(80, 80 + 26) >= 75.0
    assert calculate_percentage(80, 80 + 27) < 75.0

    # Different held counts with identical 78% give different bunks
    assert can_bunk(78, 100) == 4
    assert can_bunk(39, 50) == 2

    # Below threshold or zero held
    assert can_bunk(49, 66) == 0
    assert can_bunk(0, 0) == 0


def test_must_attend_below_and_above_threshold():
    assert must_attend(49, 66) == 2
    assert calculate_percentage(49 + 2, 66 + 2) >= 75.0
    assert calculate_percentage(49 + 1, 66 + 1) < 75.0

    # Custom user threshold (80%)
    assert must_attend(39, 50, threshold=80.0) == 5
    assert calculate_percentage(39 + 5, 50 + 5) == 80.0

    # Already above / boundary / impossible 100%
    assert must_attend(60, 80) == 0
    assert must_attend(0, 0) == 0
    assert must_attend(9, 10, threshold=100.0) == -1
