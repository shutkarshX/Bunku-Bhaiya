import json
import os
from typing import Any

from core.calc.attendance import (
    AttendanceTotals,
    calculate_effective_percentage,
    calculate_percentage,
    calculate_totals,
)
from core.parse.attendance import parse_attendance

FIXTURE_PATH = os.path.join(
    os.path.dirname(__file__), "fixtures", "attendance_sample.json"
)


def _load_fixture() -> list[dict[str, Any]]:
    with open(FIXTURE_PATH, encoding="utf-8") as f:
        return json.load(f)


def test_calculate_percentage_normal():
    assert calculate_percentage(49, 66) == 74.24
    assert calculate_percentage(60, 80) == 75.0
    assert calculate_percentage(0, 0) == 0.0


def test_calculate_effective_percentage():
    assert calculate_effective_percentage(49, 66, approved_leaves=2) == 77.27
    assert calculate_effective_percentage(49, 66) == 74.24
    assert calculate_effective_percentage(0, 0, approved_leaves=2) == 0.0


def test_calculate_totals_empty():
    assert calculate_totals([]) == AttendanceTotals(
        attended=0,
        absent=0,
        held=0,
        unfreezed=0,
        approved_leaves=0,
        percentage=0.0,
    )


def test_calculate_totals_with_fixture():
    subjects = parse_attendance(_load_fixture())
    totals = calculate_totals(subjects)

    assert totals.attended == 560
    assert totals.absent == 145
    assert totals.held == 705
    assert totals.unfreezed == 0
    assert totals.approved_leaves == 0
    assert totals.percentage == 79.43
