import unittest
from datetime import date
from unittest.mock import patch, MagicMock

from app import app
from portal.cache import (
    _SUBJECT_CACHE,
    _SINGLE_SUBJECT_CACHE,
    _TODAY_ATTENDANCE_CACHE,
    _SCHEDULE_CACHE,
    _SUBJECT_DETAILS_CACHE,
    _PORTAL_SESSION_CACHE,
    get_cached_subject,
    set_cached_subject,
    get_all_cached_subjects,
    clear_portal_session,
)
from portal.schedule import (
    get_single_subject_detail,
    get_today_attendance_details,
    get_previous_teaching_day,
    load_subject_details,
)


class TestGranularLibraryAndWorkflow(unittest.TestCase):
    def setUp(self):
        self.app = app
        self.client = self.app.test_client()
        self.client.testing = True
        self.token = "test_token_granular_123"
        clear_portal_session(self.token)

    def tearDown(self):
        clear_portal_session(self.token)

    def test_granular_subject_cache_set_and_get(self):
        """Verify subject record is stored and retrievable by subject_id, enco_id, index, and name."""
        detail = {
            "subject_name": "Operating Systems",
            "subject_id": "27931",
            "enco_id": "enc_os_123",
            "records": [{"Date": "Nov 14, 2026", "presenty": "Present"}],
            "columns": ["Date", "presenty"],
        }
        set_cached_subject(self.token, detail, subject_id="27931", enco_id="enc_os_123", index=0, subject_name="Operating Systems")

        # Retrieve by subject_id
        res_id = get_cached_subject(self.token, "27931")
        self.assertIsNotNone(res_id)
        self.assertEqual(res_id["subject_name"], "Operating Systems")

        # Retrieve by enco_id
        res_enc = get_cached_subject(self.token, "enc_os_123")
        self.assertEqual(res_enc, detail)

        # Retrieve by index
        res_idx = get_cached_subject(self.token, 0)
        self.assertEqual(res_idx, detail)

        # Retrieve by casefold name
        res_name = get_cached_subject(self.token, "operating systems")
        self.assertEqual(res_name, detail)

        # Deduplicated subjects
        all_cached = get_all_cached_subjects(self.token)
        self.assertEqual(len(all_cached), 1)

    def test_clear_portal_session_cleans_granular_cache(self):
        """Verify clear_portal_session clears all caches for the given token."""
        detail = {"subject_name": "Data Structures", "subject_id": "27932", "enco_id": "enc_ds"}
        set_cached_subject(self.token, detail, subject_id="27932")
        _TODAY_ATTENDANCE_CACHE[(self.token, "2026-11-14")] = {"classes": []}

        self.assertIsNotNone(get_cached_subject(self.token, "27932"))
        clear_portal_session(self.token)

        self.assertIsNone(get_cached_subject(self.token, "27932"))
        self.assertNotIn((self.token, "2026-11-14"), _TODAY_ATTENDANCE_CACHE)

    def test_today_attendance_details_caches_and_returns_0ms(self):
        """Verify that get_today_attendance_details checks cache and returns without network calls."""
        mock_cached_result = {
            "date": "2026-11-14",
            "is_today": True,
            "present": 3,
            "absent": 1,
            "logged": 4,
            "remaining": 4,
            "classes": [],
            "schedule": [],
        }
        _TODAY_ATTENDANCE_CACHE[(self.token, "2026-11-14")] = mock_cached_result

        result = get_today_attendance_details(self.token, target_date=date(2026, 11, 14))
        self.assertEqual(result["present"], 3)
        self.assertEqual(result["logged"], 4)

    def test_single_subject_detail_0ms_when_cached(self):
        """Verify clicking a subject row returns instantly from Library if already cached."""
        detail = {
            "subject_name": "Compiler Design",
            "subject_id": "27950",
            "records": [{"Date": "Nov 10, 2026", "presenty": "Present"}],
        }
        set_cached_subject(self.token, detail, index=2, subject_id="27950")

        # Call get_single_subject_detail for index 2: must return from cache without requiring portal session
        res = get_single_subject_detail(self.token, 2)
        self.assertEqual(res["subject_name"], "Compiler Design")

    def test_previous_day_historical_isolation(self):
        """Verify get_previous_teaching_day returns past journey marked as historical."""
        _PORTAL_SESSION_CACHE[self.token] = {
            "course_data": [
                {"subjectId": "101", "encoSubjectwiseStudentId": "enc_101", "subjectName": "Math"}
            ],
            "attendance_subjects": [
                {"subjectId": "101", "subjectName": "Math"}
            ],
            "cookies": {},
        }
        detail = {
            "subject_name": "Math",
            "subject_id": "101",
            "enco_id": "enc_101",
            "records": [
                {"Date": "Nov 13, 2026", "presenty": "Present", "noOfConsicativeLectur": "1"}
            ],
        }
        set_cached_subject(self.token, detail, subject_id="101", enco_id="enc_101", index=0)

        with patch("portal.schedule.load_today_schedule", return_value=[]):
            prev_result = get_previous_teaching_day(self.token)
            self.assertFalse(prev_result["is_today"])
            self.assertEqual(prev_result["date"], "2026-11-13")
            self.assertEqual(prev_result["present"], 1)

    def test_scenario_reset_preserves_event_decision(self):
        """Verify /scenario/reset resets calculations while strictly preserving event check."""
        with self.client.session_transaction() as sess:
            sess["logged_in"] = True
            sess["attendance_data"] = {"subjects": [{"name": "OS"}]}
            sess["planner_loaded"] = True
            sess["planner_event_checked"] = True
            sess["pending_event"] = {"date": "2026-11-14", "classes": 2, "attended": True}
            sess["today_scenario_result"] = {"projected_percentage": 82.5}
            sess["target_scenario"] = {"target": 75}

        resp = self.client.post("/scenario/reset?scenario=today")
        self.assertEqual(resp.status_code, 302)

        with self.client.session_transaction() as sess:
            # Calculation result is cleared
            self.assertNotIn("today_scenario_result", sess)
            # Event check and pending event are PRESERVED!
            self.assertTrue(sess.get("planner_event_checked"))
            self.assertIsNotNone(sess.get("pending_event"))
            self.assertEqual(sess["pending_event"]["classes"], 2)

    def test_targeted_fetch_fetches_only_scheduled_subjects(self):
        """Verify timetable-first loading fetches ONLY the 2 scheduled subjects out of 4 total."""
        _PORTAL_SESSION_CACHE[self.token] = {
            "course_data": [
                {"subjectId": "10", "encoSubjectwiseStudentId": "enc_10", "subjectName": "Math"},
                {"subjectId": "20", "encoSubjectwiseStudentId": "enc_20", "subjectName": "OS"},
                {"subjectId": "30", "encoSubjectwiseStudentId": "enc_30", "subjectName": "Database"},
                {"subjectId": "40", "encoSubjectwiseStudentId": "enc_40", "subjectName": "AI"},
            ],
            "attendance_subjects": [
                {"subjectId": "10", "subjectName": "Math"},
                {"subjectId": "20", "subjectName": "OS"},
                {"subjectId": "30", "subjectName": "Database"},
                {"subjectId": "40", "subjectName": "AI"},
            ],
            "cookies": {"JSESSIONID": "xyz"},
        }
        # Timetable for today has only Math (10) and OS (20)
        mock_schedule = [
            {"subject_id": "10", "subject": "Math", "code": "MATH101", "start_time": "09:00 AM", "end_time": "10:00 AM"},
            {"subject_id": "20", "subject": "OS", "code": "CS201", "start_time": "10:00 AM", "end_time": "11:00 AM"},
        ]

        fetched_enc_ids = []
        def mock_fetch(enc_id, index, course_data, cookies):
            fetched_enc_ids.append(enc_id)
            return {
                "index": index,
                "subject_name": f"Subject {enc_id}",
                "subject_id": enc_id,
                "records": [],
                "columns": [],
            }

        with patch("portal.schedule.load_today_schedule", return_value=mock_schedule):
            with patch("portal.schedule._fetch_single_subject_http", side_effect=mock_fetch):
                res = get_today_attendance_details(self.token, target_date=date(2026, 11, 14))
                # Only Math (enc_10) and OS (enc_20) should have been fetched!
                self.assertIn("enc_10", fetched_enc_ids)
                self.assertIn("enc_20", fetched_enc_ids)
                self.assertNotIn("enc_30", fetched_enc_ids)
                self.assertNotIn("enc_40", fetched_enc_ids)
                self.assertEqual(len(fetched_enc_ids), 2)

                # Both should now be deposited in Library
                self.assertIsNotNone(get_cached_subject(self.token, "10"))
                self.assertIsNotNone(get_cached_subject(self.token, "20"))
                self.assertIsNone(get_cached_subject(self.token, "30"))
                self.assertIsNone(get_cached_subject(self.token, "40"))

    def test_sync_live_clears_today_cache_and_resets_planner_loaded(self):
        """Verify /sync-attendance invalidates _TODAY_ATTENDANCE_CACHE and resets planner_loaded."""
        _TODAY_ATTENDANCE_CACHE[(self.token, "2026-11-14")] = {"present": 2}
        _PORTAL_SESSION_CACHE[self.token] = {
            "attendance_subjects": [{"subjectName": "Math", "attendedLecture": 10, "absentLecture": 2, "totalLecture": 12}],
            "course_data": [],
            "cookies": {"JSESSIONID": "xyz"},
        }
        with self.client.session_transaction() as sess:
            sess["logged_in"] = True
            sess["attendance_data"] = {
                "subjects": [{
                    "name": "Math",
                    "attendedLecture": 10,
                    "absentLecture": 2,
                    "totalLecture": 12,
                    "_bunkmaster_subject_details_token": self.token,
                    "_bunkmaster_remaining_today": 4,
                }]
            }
            sess["planner_loaded"] = True

        mock_fresh_subjects = [{
            "subjectName": "Math",
            "attendedLecture": 11,
            "absentLecture": 2,
            "totalLecture": 13,
            "percentage": 84.6,
        }]

        with patch("routes.auth.refresh_portal_attendance", return_value=mock_fresh_subjects):
            resp = self.client.post("/sync-attendance")
            self.assertEqual(resp.status_code, 200)

            # _TODAY_ATTENDANCE_CACHE must have been cleared for this token
            self.assertNotIn((self.token, "2026-11-14"), _TODAY_ATTENDANCE_CACHE)

            with self.client.session_transaction() as sess:
                # planner_loaded must be reset to False
                self.assertFalse(sess.get("planner_loaded", False))
                # New attendance data must reflect fresh totals
                self.assertEqual(sess["attendance_data"]["total_attended"], 11)

    def test_previous_day_endpoint_does_not_mutate_session_planner(self):
        """Verify calling GET /today-attendance?date=previous does not mutate session planner state."""
        with self.client.session_transaction() as sess:
            sess["logged_in"] = True
            sess["attendance_data"] = {
                "subjects": [{
                    "name": "Math",
                    "_bunkmaster_subject_details_token": self.token
                }]
            }
            # Planner loaded is False
            sess["planner_loaded"] = False

        mock_prev_journey = {
            "date": "2026-11-13",
            "is_today": False,
            "present": 3,
            "logged": 3,
            "remaining": 0,
            "classes": [],
        }

        with patch("routes.dashboard.get_previous_teaching_day", return_value=mock_prev_journey):
            with patch("routes.dashboard.ensure_active_portal_token", return_value=self.token):
                resp = self.client.get("/today-attendance?date=previous")
                self.assertEqual(resp.status_code, 200)
                data = resp.get_json()
                self.assertFalse(data["is_today"])

                with self.client.session_transaction() as sess:
                    # planner_loaded must still be False! Previous day did not mutate it!
                    self.assertFalse(sess.get("planner_loaded", False))

    def test_today_journey_no_classes_returns_clean_200_without_killing_session(self):
        """Verify on Sunday/weekend or empty timetable, /today-attendance returns HTTP 200 with no_classes=True."""
        _PORTAL_SESSION_CACHE[self.token] = {
            "storage_state": None,
            "cookies": {"JSESSIONID": "mock_session_123"},
            "course_data": [],
            "profile_photo_url": None,
            "attendance_subjects": [],
        }

        with self.client.session_transaction() as sess:
            sess["attendance_data"] = {
                "subjects": [{
                    "subject_id": "sub_1",
                    "name": "Math",
                    "_bunkmaster_subject_details_token": self.token
                }]
            }

        # Mock load_today_schedule to return [] (no scheduled classes today)
        with patch("portal.schedule.load_today_schedule", return_value=[]):
            with patch("routes.dashboard.ensure_active_portal_token", return_value=self.token):
                resp = self.client.get("/today-attendance")
                self.assertEqual(resp.status_code, 200)
                data = resp.get_json()
                self.assertTrue(data.get("no_classes"))
                self.assertEqual(data.get("present"), 0)
                self.assertEqual(data.get("absent"), 0)
                self.assertEqual(data.get("remaining"), 0)
                self.assertEqual(len(data.get("classes", [])), 0)
                self.assertEqual(len(data.get("schedule", [])), 0)


if __name__ == "__main__":
    unittest.main()
