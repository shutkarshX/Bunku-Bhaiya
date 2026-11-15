"""
bot/context.py — Conversational State & Student Session Management for TEIN Bot.

Maps WhatsApp Phone Numbers (or Messenger PSIDs) to NIET Student Credentials
and maintains multi-step conversational state (e.g. login flow, target percentage prompts).
"""

import os
import json
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger("tein.bot.context")

# Local persistent storage for linked phone sessions
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
SESSIONS_FILE = os.path.join(DATA_DIR, "bot_sessions.json")


def _ensure_data_dir():
    if not os.path.exists(DATA_DIR):
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
        except OSError:
            pass


def _load_sessions() -> Dict[str, Dict[str, Any]]:
    _ensure_data_dir()
    if not os.path.exists(SESSIONS_FILE):
        return {}
    try:
        with open(SESSIONS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.warning("Could not read bot sessions: %s", e)
        return {}


def _save_sessions(sessions: Dict[str, Dict[str, Any]]):
    _ensure_data_dir()
    try:
        with open(SESSIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(sessions, f, indent=2)
    except Exception as e:
        logger.error("Could not save bot sessions: %s", e)


# Ephemeral in-memory conversational states (e.g. waiting for password, waiting for target number)
# Format: { user_id: { "state": "AWAITING_PASSWORD", "data": {...}, "timestamp": ... } }
_CONVERSATION_STATES: Dict[str, Dict[str, Any]] = {}


def get_linked_student(user_id: str) -> Optional[Dict[str, Any]]:
    """Return linked student credentials for a phone number / user ID."""
    sessions = _load_sessions()
    return sessions.get(user_id)


def link_student(
    user_id: str,
    username: str,
    portal_auth_enc: str = "",
    remember_me: bool = True,
    name: str = "",
    last_attendance: Optional[Dict[str, Any]] = None,
    details_token: str = "",
) -> bool:
    """Link an Instagram / WhatsApp user to an NIET student account."""
    sessions = _load_sessions()
    sessions[user_id] = {
        "username": username.strip(),
        "portal_auth_enc": portal_auth_enc.strip(),
        "remember_me": bool(remember_me),
        "name": name.strip() or username.strip(),
        "last_attendance": last_attendance or {},
        "details_token": details_token.strip(),
    }
    _save_sessions(sessions)
    logger.info("Linked user %s to student %s (remember_me=%s)", user_id, username, remember_me)
    return True


def update_student_token(user_id: str, details_token: str) -> bool:
    """Updates the active session token for a linked student."""
    sessions = _load_sessions()
    if user_id in sessions:
        sessions[user_id]["details_token"] = details_token.strip()
        _save_sessions(sessions)
        return True
    return False


def update_student_attendance(user_id: str, attendance_snapshot: Dict[str, Any]) -> bool:
    """Updates the cached last-known attendance snapshot for a student."""
    sessions = _load_sessions()
    if user_id in sessions:
        sessions[user_id]["last_attendance"] = attendance_snapshot
        _save_sessions(sessions)
        return True
    return False


def unlink_student(user_id: str) -> bool:
    """Unlink a user account."""
    sessions = _load_sessions()
    if user_id in sessions:
        del sessions[user_id]
        _save_sessions(sessions)
        logger.info("Unlinked user %s", user_id)
        return True
    return False


def set_user_state(user_id: str, state_name: str, data: Optional[Dict[str, Any]] = None):
    """Set an active ephemeral conversational state for multi-turn flows."""
    _CONVERSATION_STATES[user_id] = {
        "state": state_name,
        "data": data or {},
    }


def get_user_state(user_id: str) -> Optional[Dict[str, Any]]:
    """Get active state for user, or None."""
    return _CONVERSATION_STATES.get(user_id)


def clear_user_state(user_id: str):
    """Clear ephemeral state for user."""
    _CONVERSATION_STATES.pop(user_id, None)
