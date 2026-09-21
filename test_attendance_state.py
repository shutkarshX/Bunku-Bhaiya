import unittest

from attendance_state import build_attendance_state, get_remaining_today


class AttendanceStateTests(unittest.TestCase):
    def test_subject_records_are_authoritative(self):
        data = {"total_attended": 999, "total_absent": 999, "subjects": [
            {"attendedLecture": 10, "absentLecture": 2, "totalUnFreezedAttendance": 1},
            {"attendedLecture": 5, "absentLecture": 3, "totalUnFreezedAttendance": 2},
        ]}
        state = build_attendance_state(data)
        self.assertEqual(state["portal"]["present"], 15)
        self.assertEqual(state["portal"]["absent"], 5)
        self.assertEqual(state["unmarked"], 3)
        self.assertEqual(state["effective"]["present"], 18)
        self.assertEqual(state["effective"]["total"], 23)

    def test_legacy_totals_are_fallback_only(self):
        state = build_attendance_state({"total_attended": 7, "total_absent": 3})
        self.assertEqual(state["portal"]["present"], 7)
        self.assertEqual(state["portal"]["absent"], 3)
        self.assertEqual(state["effective"]["total"], 10)

    def test_remaining_today_is_normalized_once(self):
        self.assertEqual(get_remaining_today({"subjects": [{"_bunkmaster_remaining_today": "6"}]}), 6)
        self.assertEqual(get_remaining_today({"subjects": [{"_bunkmaster_remaining_today": -2}]}), 0)
        self.assertEqual(get_remaining_today({"subjects": []}), 0)


if __name__ == "__main__":
    unittest.main()
