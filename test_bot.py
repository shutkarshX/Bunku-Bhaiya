"""
test_bot.py — Unit Tests for TEIN WhatsApp & Meta Platform Bot.
"""

import json
import unittest
from unittest.mock import patch, MagicMock

from app import create_app
from bot.context import (
    link_student,
    get_linked_student,
    unlink_student,
    set_user_state,
    get_user_state,
    clear_user_state,
)
from bot.formatter import (
    format_welcome,
    format_attendance_summary,
    format_today_schedule,
    format_safe_leaves,
    format_target_calculation,
    format_help,
)
from bot.engine import handle_incoming_message


class TestBotModule(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.test_user = "919999999999"

    def tearDown(self):
        unlink_student(self.test_user)
        clear_user_state(self.test_user)

    def test_webhook_verification_success(self):
        """Verify Meta handshake succeeds with correct challenge."""
        response = self.client.get(
            "/webhook?hub.mode=subscribe&hub.challenge=test_challenge_12345&hub.verify_token=tein_whatsapp_webhook_secret_2026"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data.decode("utf-8"), "test_challenge_12345")

    def test_webhook_verification_failure(self):
        """Verify Meta handshake fails with wrong token."""
        response = self.client.get(
            "/webhook?hub.mode=subscribe&hub.challenge=test_challenge_12345&hub.verify_token=wrong_secret"
        )
        self.assertEqual(response.status_code, 403)

    def test_context_linking_and_unlinking(self):
        """Verify linking and unlinking student accounts."""
        self.assertIsNone(get_linked_student(self.test_user))

        link_student(self.test_user, "2101330100123", "secret_pass", name="Test Student")
        student = get_linked_student(self.test_user)
        self.assertIsNotNone(student)
        self.assertEqual(student["username"], "2101330100123")
        self.assertEqual(student["name"], "Test Student")

        unlink_student(self.test_user)
        self.assertIsNone(get_linked_student(self.test_user))

    def test_formatters(self):
        """Verify formatters produce valid strings."""
        welcome = format_welcome("Rahul")
        self.assertIn("Rahul", welcome)

        att_msg = format_attendance_summary({
            "overall_percentage": 82.5,
            "attended_classes": 100,
            "total_classes": 121,
            "subjects": [
                {"name": "Operating Systems", "percentage": 85.0, "attended": 17, "total": 20}
            ]
        })
        self.assertIn("82.50%", att_msg)
        self.assertIn("Operating Systems", att_msg)

        today_msg = format_today_schedule({
            "date_display": "Monday, 16 Nov",
            "no_classes": False,
            "present_count": 2,
            "absent_count": 0,
            "remaining_count": 1,
            "schedule": [
                {"time": "09:10 - 10:00", "subject": "Maths", "statusLabel": "Present"}
            ]
        })
        self.assertIn("Monday, 16 Nov", today_msg)
        self.assertIn("Maths", today_msg)

        safe_msg = format_safe_leaves({
            "target_attendance": 75,
            "starting": {"percentage": 80.0},
            "maximum_leave": 5,
            "maximum_leave_days": 1,
            "maximum_leave_remaining_classes": 1,
            "projected_percentage": 75.5
        })
        self.assertIn("5 classes", safe_msg)

        target_msg = format_target_calculation({
            "target_attendance": 80,
            "starting": {"percentage": 72.0},
            "classes_needed": 14,
            "days_needed": 3,
        })
        self.assertIn("14 consecutive classes", target_msg)

        help_msg = format_help()
        self.assertIn("attendance", help_msg)

    @patch("bot.engine.send_text_message")
    def test_handle_incoming_unlinked_user(self, mock_send):
        """Verify unlinked user receives login prompt."""
        handle_incoming_message(self.test_user, "hello")
        mock_send.assert_called_once()
        args, _ = mock_send.call_args
        self.assertEqual(args[0], self.test_user)
        self.assertIn("LOGIN", args[1])

    @patch("bot.engine.send_text_message")
    @patch("portal.get_attendance")
    def test_handle_incoming_attendance_linked(self, mock_portal_att, mock_send):
        """Verify linked student querying 'att' gets attendance report."""
        link_student(self.test_user, "student01", "password123", name="Student One")
        mock_portal_att.return_value = {
            "overall_percentage": 78.4,
            "attended_classes": 78,
            "total_classes": 100,
            "subjects": []
        }

        handle_incoming_message(self.test_user, "attendance")
        self.assertTrue(mock_send.called)
        # Check last call was the attendance report
        last_msg = mock_send.call_args_list[-1][0][1]
        self.assertIn("78.40%", last_msg)

    def test_webhook_post_event(self):
        """Verify POST /webhook handles incoming WhatsApp Meta payload."""
        payload = {
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "messages": [
                                    {
                                        "from": self.test_user,
                                        "id": "wamid.HBgLM...",
                                        "type": "text",
                                        "text": {"body": "help"}
                                    }
                                ]
                            }
                        }
                    ]
                }
            ]
        }

        response = self.client.post(
            "/webhook",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data.decode("utf-8"), "EVENT_RECEIVED")

    def test_webhook_post_instagram_event(self):
        """Verify POST /webhook handles incoming Instagram Messaging payload."""
        payload = {
            "object": "instagram",
            "entry": [
                {
                    "id": "17841400000000",
                    "time": 1731670000,
                    "messaging": [
                        {
                            "sender": {"id": "ig_user_12345"},
                            "recipient": {"id": "17841400000000"},
                            "timestamp": 1731670000,
                            "message": {
                                "mid": "m_abcdef",
                                "text": "attendance"
                            }
                        }
                    ]
                }
            ]
        }

        response = self.client.post(
            "/webhook",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data.decode("utf-8"), "EVENT_RECEIVED")

    def test_webhook_post_instagram_changes_event(self):
        """Verify POST /webhook handles incoming Instagram Changes payload."""
        payload = {
            "object": "instagram",
            "entry": [
                {
                    "id": "0",
                    "time": 1794757556,
                    "changes": [
                        {
                            "field": "messages",
                            "value": {
                                "sender": {"id": "12334"},
                                "recipient": {"id": "23245"},
                                "timestamp": "1527459824",
                                "message": {"mid": "random_mid", "text": "random_text"}
                            }
                        }
                    ]
                }
            ]
        }

        response = self.client.post(
            "/webhook",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data.decode("utf-8"), "EVENT_RECEIVED")


if __name__ == "__main__":
    unittest.main()
