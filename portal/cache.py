"""Server-side caches for portal session state and attendance records."""

import time

_SUBJECT_DETAILS_CACHE = {}
_SINGLE_SUBJECT_CACHE = {}
_SUBJECT_CACHE = {}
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
    cached = _SUBJECT_DETAILS_CACHE.get(details_token)
    if cached:
        return cached
    # If individual subjects were stored in _SUBJECT_CACHE, build subject details list
    all_cached = get_all_cached_subjects(details_token)
    if all_cached:
        return all_cached
    return []


def set_cached_subject(details_token, detail, subject_id=None, enco_id=None, index=None, subject_name=None):
    """Store subject records in the granular Library under all lookup keys."""
    if not details_token or not isinstance(detail, dict):
        return
    _sweep_expired_sessions()

    keys_to_store = []
    if subject_id is not None:
        keys_to_store.append((details_token, str(subject_id).strip()))
    if enco_id is not None:
        keys_to_store.append((details_token, str(enco_id).strip()))
    if index is not None:
        keys_to_store.append((details_token, index))
        keys_to_store.append((details_token, str(index)))
    if subject_name:
        keys_to_store.append((details_token, str(subject_name).strip().casefold()))

    d_subj_id = detail.get("subject_id")
    if d_subj_id and (details_token, str(d_subj_id).strip()) not in keys_to_store:
        keys_to_store.append((details_token, str(d_subj_id).strip()))
    d_enco_id = detail.get("enco_id")
    if d_enco_id and (details_token, str(d_enco_id).strip()) not in keys_to_store:
        keys_to_store.append((details_token, str(d_enco_id).strip()))
    d_index = detail.get("index")
    if d_index is not None and (details_token, d_index) not in keys_to_store:
        keys_to_store.append((details_token, d_index))
    d_name = detail.get("subject_name")
    if d_name and (details_token, str(d_name).strip().casefold()) not in keys_to_store:
        keys_to_store.append((details_token, str(d_name).strip().casefold()))

    for key in keys_to_store:
        _SUBJECT_CACHE[key] = detail
        _SINGLE_SUBJECT_CACHE[key] = detail


def get_cached_subject(details_token, key):
    """Retrieve a subject from the granular Library by subject_id, enco_id, index, or name."""
    if not details_token or key is None:
        return None
    _sweep_expired_sessions()

    # 1. Exact match on (details_token, key)
    exact_key = (details_token, key)
    if exact_key in _SUBJECT_CACHE:
        return _SUBJECT_CACHE[exact_key]

    str_key = str(key).strip()
    if (details_token, str_key) in _SUBJECT_CACHE:
        return _SUBJECT_CACHE[(details_token, str_key)]

    casefold_key = str_key.casefold()
    if (details_token, casefold_key) in _SUBJECT_CACHE:
        return _SUBJECT_CACHE[(details_token, casefold_key)]

    if str_key.isdigit():
        int_key = (details_token, int(str_key))
        if int_key in _SUBJECT_CACHE:
            return _SUBJECT_CACHE[int_key]

    return None


def get_all_cached_subjects(details_token):
    """Return a deduplicated list of all subjects cached in the Library for this token."""
    if not details_token:
        return []
    _sweep_expired_sessions()
    seen_obj_ids = set()
    seen_sub_ids = set()
    result = []
    for k, v in list(_SUBJECT_CACHE.items()):
        if isinstance(k, tuple) and len(k) == 2 and k[0] == details_token and isinstance(v, dict):
            if id(v) in seen_obj_ids:
                continue
            sub_id = v.get("enco_id") or v.get("subject_id") or v.get("subject_name")
            if sub_id and sub_id in seen_sub_ids:
                continue
            seen_obj_ids.add(id(v))
            if sub_id:
                seen_sub_ids.add(sub_id)
            result.append(v)
    return result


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
    cached_session = _PORTAL_SESSION_CACHE.pop(details_token, None)
    if isinstance(cached_session, dict) and cached_session.get("http_session"):
        try:
            cached_session["http_session"].close()
        except Exception:
            pass
    _PROFILE_PHOTO_CACHE.pop(details_token, None)
    _TODAY_ATTENDANCE_CACHE.pop(details_token, None)
    _SCHEDULE_CACHE.pop(details_token, None)

    for cache in (_SUBJECT_CACHE, _SINGLE_SUBJECT_CACHE, _TODAY_ATTENDANCE_CACHE, _SCHEDULE_CACHE):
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

