"""Server-side caches for portal session state and attendance records."""

import time

_SUBJECT_DETAILS_CACHE = {}
_SINGLE_SUBJECT_CACHE = {}
_PORTAL_SESSION_CACHE = {}
_PROFILE_PHOTO_CACHE = {}
_TODAY_ATTENDANCE_CACHE = {}
_SCHEDULE_CACHE = {}

_SESSION_TIMESTAMPS = {}
_LAST_SWEEP_TIME = 0
MAX_SESSION_AGE = 7200  # 2 hours
MAX_SESSIONS_COUNT = 100


def _sweep_expired_sessions():
    """Purge sessions older than 2 hours or when session count exceeds capacity."""
    global _LAST_SWEEP_TIME
    now = time.time()
    if now - _LAST_SWEEP_TIME < 300:  # Run at most once every 5 minutes
        return
    _LAST_SWEEP_TIME = now

    # 1. Purge tokens older than 2 hours
    expired_tokens = [
        token for token, created_at in _SESSION_TIMESTAMPS.items()
        if now - created_at > MAX_SESSION_AGE
    ]
    for token in expired_tokens:
        clear_portal_session(token)

    # 2. If still over capacity, evict oldest tokens
    if len(_SESSION_TIMESTAMPS) > MAX_SESSIONS_COUNT:
        sorted_tokens = sorted(_SESSION_TIMESTAMPS.items(), key=lambda x: x[1])
        excess = len(sorted_tokens) - MAX_SESSIONS_COUNT
        for token, _ in sorted_tokens[:excess]:
            clear_portal_session(token)


def get_subject_details(details_token):
    """Return cached raw subject-wise attendance details for a token."""
    _sweep_expired_sessions()
    if not details_token:
        return []
    return _SUBJECT_DETAILS_CACHE.get(details_token, [])


def _get_portal_session(details_token):
    """Return the short-lived authenticated portal state for a token."""
    _sweep_expired_sessions()
    if not details_token:
        return None
    session = _PORTAL_SESSION_CACHE.get(details_token)
    if session and details_token not in _SESSION_TIMESTAMPS:
        _SESSION_TIMESTAMPS[details_token] = time.time()
    return session


def clear_portal_session(details_token):
    """Discard all server-side portal state for a planner token."""
    if not details_token:
        return

    _SESSION_TIMESTAMPS.pop(details_token, None)
    _SUBJECT_DETAILS_CACHE.pop(details_token, None)
    _PORTAL_SESSION_CACHE.pop(details_token, None)
    _PROFILE_PHOTO_CACHE.pop(details_token, None)
    _TODAY_ATTENDANCE_CACHE.pop(details_token, None)
    _SCHEDULE_CACHE.pop(details_token, None)
    for key in list(_SINGLE_SUBJECT_CACHE):
        if isinstance(key, tuple) and key and key[0] == details_token:
            _SINGLE_SUBJECT_CACHE.pop(key, None)
    # Date-specific journey cache entries use (token, ISO date) keys.
    for cache in (_TODAY_ATTENDANCE_CACHE, _SCHEDULE_CACHE):
        for key in list(cache):
            if isinstance(key, tuple) and key and key[0] == details_token:
                cache.pop(key, None)


def get_portal_profile(details_token):
    """Return lightweight profile data kept with the authenticated portal session."""
    portal_session = _get_portal_session(details_token)
    if not portal_session:
        return {}
    return {
        "photo_url": portal_session.get("profile_photo_url")
    }


def is_portal_session_active(details_token):
    """Check if the live authenticated portal session is still active in memory."""
    if not details_token:
        return False
    return _get_portal_session(details_token) is not None

