import unittest
from unittest.mock import patch, MagicMock
from app import app
from crypto_utils import encrypt_credential, decrypt_credential
from helpers import ensure_active_portal_token, ensure_planner_initialized, get_planner_token

class TestAutoAuthAndFrictionlessCalculation(unittest.TestCase):
    def setUp(self):
        self.app = app
        self.client = self.app.test_client()
        self.client.testing = True

    def test_crypto_roundtrip(self):
        with self.app.app_context():
            pw = "CollegePass#2026!"
            enc = encrypt_credential(pw)
            self.assertNotEqual(enc, pw)
            dec = decrypt_credential(enc)
            self.assertEqual(dec, pw)

    def test_login_saves_encrypted_credential_and_permanent_session(self):
        with patch("routes.auth.get_attendance") as mock_get_att:
            mock_get_att.return_value = [
                {
                    "name": "Data Structures",
                    "attended": 18,
                    "total": 20,
                    "percentage": 90.0,
                    "_bunkmaster_subject_details_token": "token_abc_123"
                }
            ]
            resp = self.client.post("/get-attendance", data={
                "username": "student01",
                "password": "secretpassword",
                "next": "home",
                "remember_me": "true"
            })
            self.assertEqual(resp.status_code, 302)

            with self.client.session_transaction() as sess:
                self.assertEqual(sess.get("portal_username"), "student01")
                self.assertTrue(sess.permanent)
                enc_pw = sess.get("portal_auth_enc")
                self.assertIsNotNone(enc_pw)
                with self.app.app_context():
                    self.assertEqual(decrypt_credential(enc_pw), "secretpassword")

    def test_login_without_remember_me_does_not_save_credential(self):
        with patch("routes.auth.get_attendance") as mock_get_att:
            mock_get_att.return_value = [
                {
                    "name": "Data Structures",
                    "attended": 18,
                    "total": 20,
                    "percentage": 90.0,
                    "_bunkmaster_subject_details_token": "token_abc_123"
                }
            ]
            resp = self.client.post("/get-attendance", data={
                "username": "student01",
                "password": "secretpassword",
                "next": "home"
            })
            self.assertEqual(resp.status_code, 302)

            with self.client.session_transaction() as sess:
                self.assertEqual(sess.get("portal_username"), "student01")
                self.assertFalse(sess.permanent)
                self.assertIsNone(sess.get("portal_auth_enc"))

    def test_ensure_active_portal_token_silent_reauth(self):
        with self.app.test_request_context():
            from flask import session
            with self.app.app_context():
                enc_pw = encrypt_credential("mysecret")
            session["portal_username"] = "student02"
            session["portal_auth_enc"] = enc_pw
            session["attendance_data"] = {
                "subjects": [
                    {
                        "name": "OS",
                        "attended": 10,
                        "total": 12,
                        "percentage": 83.3,
                        "_bunkmaster_subject_details_token": "expired_token_999"
                    }
                ]
            }

            # Mock is_portal_session_active to return False (simulating 1-hour expiration or server restart)
            with patch("helpers.is_portal_session_active", return_value=False):
                with patch("portal.get_attendance") as mock_login:
                    mock_login.return_value = [
                        {
                            "name": "OS",
                            "attended": 11,
                            "total": 13,
                            "percentage": 84.6,
                            "_bunkmaster_subject_details_token": "brand_new_token_777"
                        }
                    ]
                    token = ensure_active_portal_token()
                    self.assertEqual(token, "brand_new_token_777")
                    mock_login.assert_called_once_with("student02", "mysecret")

    def test_frictionless_calculate_target_without_prior_sync_or_load(self):
        with self.client.session_transaction() as sess:
            sess["logged_in"] = True
            sess["username"] = "student03"
            sess["portal_username"] = "student03"
            sess["attendance_data"] = {
                "percentage": 80.0,
                "attended": 40,
                "total": 50,
                "subjects": [
                    {
                        "name": "Math",
                        "attended": 40,
                        "total": 50,
                        "percentage": 80.0
                    }
                ]
            }
            # Note: planner_loaded is NOT set!
            self.assertFalse(sess.get("planner_loaded", False))

        with patch("helpers.ensure_active_portal_token", return_value=None):
            resp = self.client.post("/scenario/target", data={"target_attendance": "75"})
            self.assertEqual(resp.status_code, 302)
            self.assertIn("/what-if?scenario=target", resp.headers["Location"])

            with self.client.session_transaction() as sess:
                result = sess.get("target_scenario")
                self.assertIsNotNone(result)
                self.assertTrue(result.get("valid", False))

    def test_today_event_context_and_effective_attendance_sharing(self):
        """Verify today's class count prompts event check once, and the answer is shared across all scenarios."""
        with self.client.session_transaction() as sess:
            sess["logged_in"] = True
            sess["username"] = "student04"
            sess["portal_username"] = "student04"
            sess["attendance_data"] = {
                "percentage": 80.0,
                "total_attended": 40,
                "total_classes": 50,
                "subjects": [
                    {
                        "name": "Math",
                        "attendedLecture": 40,
                        "absentLecture": 10,
                        "percentage": 80.0,
                        "_bunkmaster_subject_details_token": "token_test_today"
                    }
                ]
            }

        # 1. Simulate portal reporting 4 classes logged, 4 classes remaining today
        with patch("portal.get_today_attendance", return_value=(4, 4)):
            with patch("helpers.ensure_active_portal_token", return_value="token_test_today"):
                # Visit what-if
                resp = self.client.get("/what-if")
                self.assertEqual(resp.status_code, 200)

                with self.client.session_transaction() as sess:
                    # Planner loaded is True, but event is NOT checked yet because 4 classes remain
                    self.assertTrue(sess.get("planner_loaded"))
                    self.assertFalse(sess.get("planner_event_checked", False))
                    self.assertEqual(sess["attendance_data"]["subjects"][0]["_bunkmaster_remaining_today"], 4)

        # 2. Answer the event question once: user attended an event covering 3 classes
        resp = self.client.post("/event", data={
            "event_action": "save",
            "event_classes": "3",
            "event_attended": "yes",
            "return_to": "/what-if?scenario=sessional"
        })
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/what-if?scenario=sessional", resp.headers["Location"])

        # Check session: pending_event is set, planner_event_checked is True
        with self.client.session_transaction() as sess:
            self.assertTrue(sess.get("planner_event_checked"))
            event = sess.get("pending_event")
            self.assertIsNotNone(event)
            self.assertEqual(event["classes"], 3)
            self.assertTrue(event["attended"])

        # 3. Now calculate today scenario: it must share the pending_event without prompting again
        resp = self.client.post("/scenario/today", data={"attended": "1", "leave": "0"})
        self.assertEqual(resp.status_code, 302)
        with self.client.session_transaction() as sess:
            today_res = sess.get("today_scenario_result")
            self.assertIsNotNone(today_res)
            # Effective attended should be portal (40) + event_attended (3) + today attended (1) = 44
            # Total should be portal (50) + event_classes (3) + today attended (1) = 54
            self.assertEqual(today_res["projected_attended"], 44)
            self.assertEqual(today_res["projected_total"], 54)

        # 4. Target scenario must also share this exact same pending_event
        resp = self.client.post("/scenario/target", data={"target_attendance": "75"})
        self.assertEqual(resp.status_code, 302)
        with self.client.session_transaction() as sess:
            target_res = sess.get("target_scenario")
            self.assertIsNotNone(target_res)
            # Starting attended in target scenario starts from effective: 40 + 3 = 43
            self.assertEqual(target_res["starting"]["attended"], 43)
            self.assertEqual(target_res["starting"]["total"], 53)

if __name__ == "__main__":
    unittest.main()
