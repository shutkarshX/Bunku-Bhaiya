import pytest
from core.calc.bunk import can_bunk, must_attend
from core.calc.scenarios import effective_counts


def test_effective_counts_defaults_to_actual():
    assert effective_counts(49, 66, approved_leaves=2) == (51, 66)
    assert effective_counts(49, 66, approved_leaves=2, include_leaves=False) == (49, 66)


def test_effective_counts_with_unfreezed_split():
    # 4 unfreezed total, user marks 3 as present and 1 as absent
    att, held = effective_counts(
        49,
        66,
        approved_leaves=2,
        unfreezed_present=3,
        unfreezed_total=4,
    )
    assert (att, held) == (54, 70)
    assert can_bunk(att, held) == 2
    assert must_attend(att, held) == 0


def test_effective_counts_rejects_invalid_unfreezed():
    with pytest.raises(ValueError, match="non-negative"):
        effective_counts(49, 66, unfreezed_present=-1, unfreezed_total=2)
    with pytest.raises(ValueError, match="exceed"):
        effective_counts(49, 66, unfreezed_present=3, unfreezed_total=2)
