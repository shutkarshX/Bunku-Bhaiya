import pytest
from core.calc.bunk import can_bunk, must_attend
from core.calc.scenarios import effective_counts, project_attendance


def test_effective_counts_defaults_to_actual():
    assert effective_counts(49, 66, approved_leaves=2, unfreezed=3) == (51, 66)
    assert effective_counts(49, 66, approved_leaves=2, unfreezed=3, include_leaves=False) == (49, 66)


def test_effective_counts_include_leaves_only():
    att, held = effective_counts(49, 66, approved_leaves=2, include_leaves=True)
    assert (att, held) == (51, 66)
    assert must_attend(att, held) == 0
    assert can_bunk(att, held) == 2


def test_effective_counts_unfreezed_present_and_absent():
    assert effective_counts(
        49, 66, unfreezed=2, unfreezed_mode="present"
    ) == (51, 68)
    assert effective_counts(
        49, 66, unfreezed=2, unfreezed_mode="absent"
    ) == (49, 68)


def test_effective_counts_both_toggles_enabled():
    att, held = effective_counts(
        49,
        66,
        approved_leaves=2,
        unfreezed=3,
        include_leaves=True,
        unfreezed_mode="present",
    )
    assert (att, held) == (54, 69)


def test_effective_counts_rejects_invalid_mode():
    with pytest.raises(ValueError):
        effective_counts(49, 66, unfreezed_mode="invalid")  # type: ignore[arg-type]


def test_project_attendance_attend_and_skip():
    assert project_attendance(49, 66, attend_next=2) == (51, 68, 75.0)
    assert project_attendance(80, 80, skip_next=26) == (80, 106, 75.47)
    assert project_attendance(49, 66, attend_next=3, skip_next=1) == (52, 70, 74.29)


def test_project_attendance_negative_raises():
    with pytest.raises(ValueError):
        project_attendance(49, 66, attend_next=-1)
    with pytest.raises(ValueError):
        project_attendance(49, 66, skip_next=-1)
