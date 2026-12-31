def effective_counts(
    attended: int,
    held: int,
    *,
    approved_leaves: int = 0,
    include_leaves: bool = True,
    unfreezed_present: int = 0,
    unfreezed_total: int = 0,
) -> tuple[int, int]:
    """Adjust (attended, held) counts for actual leaves and user-selected unfreezed classes.

    Defaults to actual attendance (include_leaves=True) with unfreezed=0.
    # UNKNOWN: Verify against a live unfreezed > 0 HAR that totalUnFreezedAttendance
    # is never already included in totalWithOutMakeupLectureCount (held).
    """
    if unfreezed_present < 0 or unfreezed_total < 0:
        raise ValueError("unfreezed_present and unfreezed_total must be non-negative")
    if unfreezed_present > unfreezed_total:
        raise ValueError("unfreezed_present cannot exceed unfreezed_total")

    adj_attended = attended + (max(0, approved_leaves) if include_leaves else 0)
    adj_attended += unfreezed_present
    adj_held = held + unfreezed_total
    return adj_attended, adj_held
