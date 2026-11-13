"""Server-side caches for portal session state and attendance records."""

_SUBJECT_DETAILS_CACHE = {}
_SINGLE_SUBJECT_CACHE = {}
_PORTAL_SESSION_CACHE = {}
_PROFILE_PHOTO_CACHE = {}
_TODAY_ATTENDANCE_CACHE = {}
_SCHEDULE_CACHE = {}


def get_subject_details(details_token):
    """Return cached raw subject-wise attendance details for a token."""
    if not details_token:
        return []
    return _SUBJECT_DETAILS_CACHE.get(details_token, [])


def _get_portal_session(details_token):
    """Return the short-lived authenticated portal state for a token."""
    return _PORTAL_SESSION_CACHE.get(details_token)


def clear_portal_session(details_token):
    """Discard all server-side portal state for a planner token."""
    if not details_token:
        return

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
